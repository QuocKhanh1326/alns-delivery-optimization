import pandas as pd
import numpy as np
import math
import random
import os
from typing import List, Tuple
import copy
import time

try:
    from .config import WINDOW_SIZE, SOLOMON_BKS, resolve_dataset_path
    from .data_loader import DataLoaderMixin
    from .local_search import LocalSearchMixin
    from .destroy_operators import DestroyOperatorsMixin
    from .repair_operators import RepairOperatorsMixin
except ImportError:
    from config import WINDOW_SIZE, SOLOMON_BKS, resolve_dataset_path
    from data_loader import DataLoaderMixin
    from local_search import LocalSearchMixin
    from destroy_operators import DestroyOperatorsMixin
    from repair_operators import RepairOperatorsMixin

class VRPTWSolver(DataLoaderMixin, LocalSearchMixin, DestroyOperatorsMixin, RepairOperatorsMixin):
    def __init__(self, dataset_path, vehicle_capacity=None, dataset_name=None):
        if not os.path.exists(dataset_path):
            resolved = resolve_dataset_path(dataset_path)
            if os.path.exists(resolved):
                dataset_path = resolved
                
        if dataset_name is None:
            dataset_name = os.path.splitext(os.path.basename(dataset_path))[0]
        self.dataset_name = dataset_name.upper()
        
        self.data = pd.read_csv(dataset_path)
        self.customers = len(self.data)
        
        self.coordinates = self.data[['XCOORD.', 'YCOORD.']].values
        self.coordinates_list = self.coordinates.tolist()
        self.demands = self.data['DEMAND'].values.astype(np.float64)
        self.ready_times = self.data['READY TIME'].values.astype(np.float64)
        self.due_dates = self.data['DUE DATE'].values.astype(np.float64)
        self.service_times = self.data['SERVICE TIME'].values.astype(np.float64)
        
        if vehicle_capacity is not None:
            self.vehicle_capacity = float(vehicle_capacity)
        elif 'CAPACITY' in self.data.columns:
            self.vehicle_capacity = float(self.data['CAPACITY'].iloc[0])
        else:
            name_upper = self.dataset_name.upper()
            if 'C2' in name_upper and 'RC2' not in name_upper:
                self.vehicle_capacity = 700.0
            elif 'R2' in name_upper or 'RC2' in name_upper:
                self.vehicle_capacity = 1000.0
            else:
                max_cust_demand = float(np.max(self.demands[1:])) if len(self.demands) > 1 else 10.0
                sum_cust_demand = float(np.sum(self.demands[1:])) if len(self.demands) > 1 else 100.0
                if max_cust_demand > 0:
                    self.vehicle_capacity = max(200.0, math.ceil(sum_cust_demand / 10.0 / 50.0) * 50.0)
                else:
                    self.vehicle_capacity = 200.0
        
        self.distance_matrix = self._calculate_distance_matrix()
        
        self.distance_matrix_list = self.distance_matrix.tolist()
        self.demands_list = self.demands.tolist()
        self.ready_times_list = self.ready_times.tolist()
        self.due_dates_list = self.due_dates.tolist()
        self.service_times_list = self.service_times.tolist()
        
        self.k_nearest = {}
        for i in range(1, self.customers):
            dists = []
            for j in range(1, self.customers):
                if i != j:
                    dists.append((self.distance_matrix[i][j], j))
            dists.sort()
            self.k_nearest[i] = set(c for _, c in dists[:20])
        
        self.initial_temperature = 100.0
        self.temperature = self.initial_temperature
        self.cooling_rate = 0.99975
        self.min_temperature = 0.01
        
        self.destroy_operators = [
            'random_removal', 'shaw_removal', 'worst_removal',
            'route_removal', 'cluster_removal', 'history_node_pair_removal',
            'history_request_pair_removal', 'intertwined_removal', 'temporal_bottleneck_removal'
        ]
        self.repair_operators = ['greedy_insert', 'regret2_insert', 'regret3_insert']
        
        self.operator_weights = {op: 1.0 for op in self.destroy_operators + self.repair_operators}
        self.operator_calls = {op: 0 for op in self.operator_weights}
        self.operator_successes = {op: 0 for op in self.operator_weights}
        
        self.segment_length = 100
        self.segment_scores = {op: 0.0 for op in self.operator_weights}
        self.segment_calls = {op: 0 for op in self.operator_weights}
        self.reaction_factor = 0.1
        
        self.sigma1 = 33; self.sigma2 = 9; self.sigma3 = 3
        
        self.elite_solutions = []
        self.elite_size = 100
        self.h_req = np.zeros((self.customers, self.customers), dtype=np.float64)
        self.h_edge = np.full((self.customers, self.customers), float('inf'), dtype=np.float64)
        
        self.accepted_solutions_hash = set()
        
        self.diag = {
            'time_multistart': 0.0,
            'time_vehicle_min': 0.0,
            'time_alns_loop': 0.0,
            'time_squeeze_total': 0.0,
            'time_local_search': 0.0,
            'squeeze_count': 0,
            'vm_stubborn_customers': {},
            'vm_strategy_results': {},
            'vm_best_near_miss': None,
            'vm_route_utilization': [],
            'sa_total_iters': 0,
            'sa_accept_improve': 0,
            'sa_accept_equal': 0,
            'sa_accept_worse': 0,
            'sa_reject': 0,
            'sa_temp_log': [],
        }
        
        self.consecutive_squeeze_failures = 0
        self.in_feasibility_search = False

    def _diag_record_stubborn(self, unassigned_list):
        for c in unassigned_list:
            self.diag['vm_stubborn_customers'][c] = self.diag['vm_stubborn_customers'].get(c, 0) + 1

    def _diag_record_vm_strategy(self, strategy, success):
        if strategy not in self.diag['vm_strategy_results']:
            self.diag['vm_strategy_results'][strategy] = {'attempts': 0, 'successes': 0}
        self.diag['vm_strategy_results'][strategy]['attempts'] += 1
        if success:
            self.diag['vm_strategy_results'][strategy]['successes'] += 1

    def _diag_print_route_utilization(self, routes, label=""):
        print(f"  [DIAG-RouteUtil] {label} Route Utilization:")
        for i, route in enumerate(routes):
            custs = [c for c in route if c != 0]
            if not custs:
                continue
            demand = self._calculate_route_demand(route)
            demand_pct = demand / self.vehicle_capacity * 100
            times = self._precompute_route_times(route)
            tw_slacks = []
            for pos in range(1, len(route) - 1):
                c = route[pos]
                arrival = times[pos]
                slack = self.due_dates[c] - max(arrival, self.ready_times[c]) - self.service_times[c]
                tw_slacks.append(slack)
            avg_slack = sum(tw_slacks) / len(tw_slacks) if tw_slacks else 0
            min_slack = min(tw_slacks) if tw_slacks else 0
            print(f"    R{i:2d}: {len(custs):2d} custs, demand={demand:3.0f}/{self.vehicle_capacity} ({demand_pct:5.1f}%), "
                  f"TW_slack avg={avg_slack:6.1f} min={min_slack:6.1f}")

    def _diag_print_unassigned_analysis(self, unassigned, routes, label=""):
        if not unassigned:
            return
        print(f"  [DIAG-Unassigned] {label}: Analyzing {len(unassigned)} unassigned customers:")
        for c in unassigned[:8]:
            tw_width = self.due_dates[c] - self.ready_times[c]
            demand_c = self.demands[c]
            cap_ok_count = 0
            tw_ok_count = 0
            for ri, route in enumerate(routes):
                custs = [x for x in route if x != 0]
                if not custs:
                    cap_ok_count += 1; tw_ok_count += 1
                    continue
                rd = self._calculate_route_demand(route)
                if rd + demand_c <= self.vehicle_capacity:
                    cap_ok_count += 1
                    times = self._precompute_route_times(route)
                    for pos in range(1, len(route)):
                        if self._can_insert_fast(route, pos, c, times):
                            tw_ok_count += 1
                            break
            print(f"    Cust {c:3d}: TW=[{self.ready_times[c]:.0f},{self.due_dates[c]:.0f}] "
                  f"width={tw_width:.0f}, demand={demand_c:.0f}, "
                  f"cap_ok_routes={cap_ok_count}/{len(routes)}, "
                  f"tw_ok_routes={tw_ok_count}/{len(routes)}")

    def _diag_print_stubborn_summary(self):
        stubborn = self.diag['vm_stubborn_customers']
        if not stubborn:
            return
        sorted_stubborn = sorted(stubborn.items(), key=lambda x: -x[1])[:10]
        print(f"  [DIAG-Stubborn] Top stubborn customers (cust_id: fail_count):")
        for c, count in sorted_stubborn:
            tw_width = self.due_dates[c] - self.ready_times[c]
            print(f"    Cust {c:3d}: failed {count:3d}x | TW=[{self.ready_times[c]:.0f},{self.due_dates[c]:.0f}] "
                  f"width={tw_width:.0f} | demand={self.demands[c]:.0f}")

    def _diag_print_vm_strategy_summary(self):
        results = self.diag['vm_strategy_results']
        if not results:
            return
        print(f"  [DIAG-VMStrategy] Strategy success rates:")
        for strat, data in sorted(results.items()):
            rate = data['successes'] / data['attempts'] * 100 if data['attempts'] > 0 else 0
            print(f"    {strat:25s}: {data['successes']:3d}/{data['attempts']:3d} ({rate:5.1f}%)")

    def _diag_print_operator_report(self):
        print(f"\n{'='*70}")
        print(f"[DIAG] OPERATOR PERFORMANCE REPORT")
        print(f"{'='*70}")
        print(f"  {'Operator':<20s} {'Calls':>6s} {'Success':>7s} {'Rate':>7s} {'Weight':>7s}")
        print(f"  {'-'*50}")
        for op in self.destroy_operators + self.repair_operators:
            calls = self.operator_calls.get(op, 0)
            succ = self.operator_successes.get(op, 0)
            rate = succ / calls * 100 if calls > 0 else 0
            weight = self.operator_weights.get(op, 0)
            print(f"  {op:<20s} {calls:>6d} {succ:>7d} {rate:>6.1f}% {weight:>7.3f}")

    def _diag_print_sa_report(self):
        d = self.diag
        total = d['sa_total_iters']
        if total == 0:
            return
        print(f"\n{'='*70}")
        print(f"[DIAG] SA ACCEPTANCE REPORT")
        print(f"{'='*70}")
        print(f"  Total iterations:       {total}")
        print(f"  Accept (improve best):  {d['sa_accept_improve']:>6d} ({d['sa_accept_improve']/total*100:5.1f}%)")
        print(f"  Accept (improve curr):  {d['sa_accept_equal']:>6d} ({d['sa_accept_equal']/total*100:5.1f}%)")
        print(f"  Accept (worse, SA):     {d['sa_accept_worse']:>6d} ({d['sa_accept_worse']/total*100:5.1f}%)")
        print(f"  Reject:                 {d['sa_reject']:>6d} ({d['sa_reject']/total*100:5.1f}%)")
        if d['sa_temp_log']:
            print(f"  Temperature trajectory:")
            for it, t in d['sa_temp_log']:
                print(f"    Iter {it:5d}: Temp = {t:.4f}")

    def _diag_print_timing_report(self):
        d = self.diag
        total = d['time_multistart'] + d['time_vehicle_min'] + d['time_alns_loop']
        print(f"\n{'='*70}")
        print(f"[DIAG] TIMING BREAKDOWN")
        print(f"{'='*70}")
        print(f"  Multi-start:         {d['time_multistart']:>8.1f}s ({d['time_multistart']/total*100 if total>0 else 0:5.1f}%)")
        print(f"  Vehicle minimization:{d['time_vehicle_min']:>8.1f}s ({d['time_vehicle_min']/total*100 if total>0 else 0:5.1f}%)")
        print(f"  ALNS main loop:      {d['time_alns_loop']:>8.1f}s ({d['time_alns_loop']/total*100 if total>0 else 0:5.1f}%)")
        print(f"    - Squeeze attempts:{d['time_squeeze_total']:>8.1f}s (count={d['squeeze_count']})")
        print(f"    - Local search:    {d['time_local_search']:>8.1f}s")
        print(f"  TOTAL:               {total:>8.1f}s")

    def _diag_print_full_report(self):
        self._diag_print_timing_report()
        self._diag_print_operator_report()
        self._diag_print_sa_report()
        self._diag_print_stubborn_summary()
        self._diag_print_vm_strategy_summary()

    def solve(self, max_iterations=None, time_limit=3600):
        if max_iterations is None:
            max_iterations = 10000
        start_time = time.time()

        ms_start = time.time()
        
        num_starts = 3
        print(f"Generating initial solutions (multi-start x{num_starts+1})...")
        best_solution = self.savings_insertion()
        best_solution = self.apply_local_search(best_solution, phase='intensification')
        best_cost = self._calculate_routes_cost(best_solution)
        
        for start_idx in range(num_starts):
            if start_idx % 2 == 0:
                candidate = self._randomized_nearest_neighbor()
            else:
                k_val = 2 if start_idx == 1 else 3
                empty_routes = [[0, 0]]
                cust_list = list(range(1, self.customers))
                random.shuffle(cust_list)
                candidate, unassigned = self.regret_k_enhanced(empty_routes, cust_list, k=k_val, noise=self.max_noise * 0.1, allow_new_route=True)
                if unassigned:
                    candidate = self._randomized_nearest_neighbor()
            
            candidate = self.apply_local_search(candidate, phase='intensification')
            candidate_cost = self._calculate_routes_cost(candidate)
            if candidate_cost < best_cost:
                best_solution = candidate
                best_cost = candidate_cost
        
        best_solution = self.apply_local_search(best_solution, phase='heavy')
        best_cost = self._calculate_routes_cost(best_solution)
        
        current_solution = self._copy_routes(best_solution)
        current_cost = best_cost
        
        self.diag['time_multistart'] = time.time() - ms_start
        print(f"Initial solution: Vehicles = {best_cost[0]}, Distance = {self._format_distance(best_cost[1])}")
        
        z0 = best_cost[1]
        w = 0.05
        self.initial_temperature = max(1.0, (w * z0) / math.log(2))
        self.temperature = self.initial_temperature
        self.min_temperature = 0.01
        self.cooling_rate = (self.min_temperature / self.initial_temperature) ** (1.0 / max_iterations)

        vm_start = time.time()
        best_solution = self._vehicle_minimization_phase(best_solution, max_phase_iterations=max_iterations)
        best_cost = self._calculate_routes_cost(best_solution)
        current_solution = self._copy_routes(best_solution)
        current_cost = best_cost
        self.diag['time_vehicle_min'] = time.time() - vm_start
        
        self._update_historical_memory(best_solution, best_cost)
        self.temperature = self.initial_temperature
        
        iteration = 0
        phase_iterations = 0
        intensification = True
        last_improvement_iter = 0
        no_improve_count = 0
        
        print(f"Post-VehicleMin: Vehicles = {best_cost[0]}, Distance = {self._format_distance(best_cost[1])}")
        print(f"Starting ALNS optimization ({max_iterations} iterations)...\n")
        
        alns_start = time.time()
        
        while iteration < max_iterations:
            elapsed_time = time.time() - start_time
            if elapsed_time > time_limit:
                break
            
            iteration += 1
            phase_iterations += 1
            
            stagnation_gap = iteration - last_improvement_iter
            
            stag_threshold = max(300, int(max_iterations * 0.03))
            stag_interval = max(120, int(max_iterations * 0.012))
            if stagnation_gap > stag_threshold and stagnation_gap % stag_interval == 0:
                active_routes_p = [r for r in best_solution if len(r) > 2]
                avg_len_p = (self.customers - 1) / max(1, len(active_routes_p))
                
                if stagnation_gap > 400:
                    p_rate = 0.35 if avg_len_p >= 20 else 0.25
                else:
                    p_rate = 0.22 if avg_len_p >= 20 else 0.16
                    
                k_perturb = int(self.customers * p_rate)
                rand_val = random.random()
                
                if rand_val < 0.45:
                    pert_sol, p_bank = self.intertwined_removal(self._copy_routes(best_solution), k=k_perturb)
                elif rand_val < 0.75:
                    num_routes = 2 if avg_len_p >= 20 else 1
                    pert_sol, p_bank = self.route_removal(self._copy_routes(best_solution), num_routes=num_routes)
                else:
                    pert_sol, p_bank = self.shaw_removal(self._copy_routes(best_solution), k=k_perturb)
                
                perturb_noise = max(5.0, 15.0 * random.random()) if stagnation_gap > 400 else self.max_noise * 0.6
                pert_sol, _ = self.regret_k_enhanced(pert_sol, p_bank, k=3, noise=perturb_noise)
                
                current_solution = pert_sol
                current_cost = self._calculate_routes_cost(pert_sol)
                
                if stagnation_gap > 400:
                    dynamic_reheat_factor = random.uniform(0.40, 0.70)
                    self.temperature = max(self.temperature, self.initial_temperature * dynamic_reheat_factor)
                else:
                    progress = iteration / max_iterations
                    if progress < 0.85:
                        reheat_factor = 0.35 * (1.0 - progress)
                        self.temperature = max(self.temperature, self.initial_temperature * reheat_factor)
                        
            if phase_iterations >= 300:
                intensification = not intensification
                phase_iterations = 0
            
            progress_ratio = iteration / max_iterations
            stagnation_gap = iteration - last_improvement_iter
            
            active_routes = [r for r in current_solution if len(r) > 2]
            avg_route_len = (self.customers - 1) / max(1, len(active_routes))
            
            if avg_route_len >= 20:
                k_base_max, k_base_min = 40, 15
            else:
                k_base_max, k_base_min = 30, 10
            
            if stagnation_gap > 200:
                k_boost = 15 if avg_route_len >= 20 else 10
                k = max(k_base_min, min(k_base_max + k_boost, int(k_base_min + (k_base_max - k_base_min + k_boost) * progress_ratio * 1.5)))
            elif stagnation_gap > 50:
                k = max(k_base_min, min(k_base_max + 10, int(k_base_min + (k_base_max - k_base_min) * progress_ratio * 1.5)))
            elif stagnation_gap > 20:
                k = max(k_base_min - 2, min(k_base_max, int(k_base_min - 2 + (k_base_max - k_base_min) * progress_ratio)))
            else:
                k = max(5, min(k_base_max - 5, int(8 + (k_base_max - 10) * progress_ratio)))
            
            destroy_operator = self.roulette_wheel_select(self.destroy_operators)
            repair_operator = self.roulette_wheel_select(self.repair_operators)
            
            if destroy_operator == 'random_removal':
                destroyed_sol, request_bank = self.random_removal(current_solution, k=k)
            elif destroy_operator == 'shaw_removal':
                destroyed_sol, request_bank = self.shaw_removal(current_solution, k=k)
            elif destroy_operator == 'worst_removal':
                destroyed_sol, request_bank = self.worst_removal(current_solution, k=k)
            elif destroy_operator == 'cluster_removal':
                destroyed_sol, request_bank = self.cluster_removal(current_solution, k=k)
            elif destroy_operator == 'history_node_pair_removal':
                destroyed_sol, request_bank = self.history_node_pair_removal(current_solution, k=k)
            elif destroy_operator == 'history_request_pair_removal':
                destroyed_sol, request_bank = self.history_request_pair_removal(current_solution, k=k)
            elif destroy_operator == 'intertwined_removal':
                destroyed_sol, request_bank = self.intertwined_removal(current_solution, k=k)
            elif destroy_operator == 'temporal_bottleneck_removal':
                destroyed_sol, request_bank = self.temporal_bottleneck_removal(current_solution, k=k)
            else:
                num_routes_to_remove = 1 if intensification else random.randint(1, 2)
                destroyed_sol, request_bank = self.route_removal(current_solution, num_routes=num_routes_to_remove)
            
            noise = self.max_noise * (1 - progress_ratio) if not intensification else 0.0
            
            if repair_operator == 'greedy_insert':
                new_solution, _ = self.greedy_insert_enhanced(destroyed_sol, request_bank, noise=noise)
            elif repair_operator == 'regret2_insert':
                new_solution, _ = self.regret_k_enhanced(destroyed_sol, request_bank, k=2, noise=noise)
            elif repair_operator == 'regret3_insert':
                new_solution, _ = self.regret_k_enhanced(destroyed_sol, request_bank, k=3, noise=noise)
            else:
                new_solution, _ = self.regret_k_insert_only(destroyed_sol, request_bank, noise=noise)
            
            new_cost_raw = self._calculate_routes_cost(new_solution)
            
            is_promising = (
                new_cost_raw[0] < best_cost[0] or
                (new_cost_raw[0] == best_cost[0] and new_cost_raw[1] < current_cost[1] * 1.05)
            )
            
            run_ls = is_promising

            active_routes = [r for r in current_solution if len(r) > 2]
            avg_route_len = (self.customers - 1) / max(1, len(active_routes))
            
            ls_start = time.time()
            if run_ls:
                if avg_route_len >= 20:
                    heavy_freq = 200
                else:
                    heavy_freq = 100 if stagnation_gap < 200 else 250
                    
                n_adj = 1 if iteration % heavy_freq == 0 else 0
                target_idxs = self._get_target_indices_for_search(current_solution, new_solution, num_adjacent=n_adj)
                if iteration % heavy_freq == 0:
                    new_solution = self.apply_local_search(new_solution, phase='heavy', target_route_indices=target_idxs)
                else:
                    new_solution = self.apply_local_search(new_solution, phase='intensification', target_route_indices=target_idxs)
            self.diag['time_local_search'] += time.time() - ls_start
            
            new_cost = self._calculate_routes_cost(new_solution) if run_ls else new_cost_raw

            self.operator_calls[destroy_operator] += 1
            self.operator_calls[repair_operator] += 1
            self.segment_calls[destroy_operator] = self.segment_calls.get(destroy_operator, 0) + 1
            self.segment_calls[repair_operator] = self.segment_calls.get(repair_operator, 0) + 1
            
            sol_hash = tuple(tuple(r) for r in new_solution if len(r) > 2)
            is_new_state = sol_hash not in self.accepted_solutions_hash
            
            accept = False
            score = 0
            self.diag['sa_total_iters'] += 1
            
            if new_cost[0] < best_cost[0]:
                best_solution = self._copy_routes(new_solution)
                best_cost = new_cost
                current_solution = self._copy_routes(new_solution)
                current_cost = new_cost
                accept = True
                score = self.sigma1
                self.accepted_solutions_hash.add(sol_hash)
                last_improvement_iter = iteration
                self.operator_successes[destroy_operator] += 1
                self.operator_successes[repair_operator] += 1
                self.diag['sa_accept_improve'] += 1
                self.consecutive_squeeze_failures = 0
                
                self.elite_solutions.append((new_cost, self._copy_routes(new_solution)))
                self.elite_solutions.sort(key=lambda x: x[0])
                if len(self.elite_solutions) > self.elite_size:
                    self.elite_solutions.pop()
                
                print(f"[Iter {iteration:4d}] NEW BEST: Vehicles = {best_cost[0]:3d}, Distance = {self._format_distance(best_cost[1])}")
            
            elif new_cost[0] == best_cost[0] and new_cost[1] < best_cost[1]:
                best_solution = self._copy_routes(new_solution)
                best_cost = new_cost
                current_solution = self._copy_routes(new_solution)
                current_cost = new_cost
                accept = True
                score = self.sigma1
                self.accepted_solutions_hash.add(sol_hash)
                last_improvement_iter = iteration
                self.operator_successes[destroy_operator] += 1
                self.operator_successes[repair_operator] += 1
                self.diag['sa_accept_improve'] += 1
                self.consecutive_squeeze_failures = 0
                
                self.elite_solutions.append((new_cost, self._copy_routes(new_solution)))
                self.elite_solutions.sort(key=lambda x: x[0])
                if len(self.elite_solutions) > self.elite_size:
                    self.elite_solutions.pop()
                
                print(f"[Iter {iteration:4d}] NEW BEST: Vehicles = {best_cost[0]:3d}, Distance = {self._format_distance(best_cost[1])}")
            
            elif new_cost[0] > best_cost[0]:
                vehicle_delta = new_cost[0] - current_cost[0]
                progress = iteration / max_iterations
                if vehicle_delta == 1 and stagnation_gap > 200 and progress < 0.5 and new_cost[0] <= best_cost[0] + 1:
                    penalty = 1000 * vehicle_delta
                    delta = penalty + max(0, new_cost[1] - current_cost[1])
                    if self.temperature > 1.0:
                        prob = math.exp(-delta / (self.temperature * 10 + 1e-6))
                        if random.random() < prob:
                            current_solution = self._copy_routes(new_solution)
                            current_cost = new_cost
                            accept = True
                            score = self.sigma3 if is_new_state else 0
                            self.accepted_solutions_hash.add(sol_hash)
                            self.diag['sa_accept_worse'] += 1
                if not accept:
                    self.diag['sa_reject'] += 1

            elif new_cost < current_cost:
                current_solution = self._copy_routes(new_solution)
                current_cost = new_cost
                accept = True
                score = self.sigma2 if is_new_state else 0
                self.accepted_solutions_hash.add(sol_hash)
                self.operator_successes[destroy_operator] += 1
                self.operator_successes[repair_operator] += 1
                self.diag['sa_accept_equal'] += 1
            
            else:
                if new_cost[0] == current_cost[0]:
                    delta = new_cost[1] - current_cost[1]
                    if self.temperature > self.min_temperature and delta > 0:
                        prob = math.exp(-delta / (self.temperature + 1e-6))
                        if random.random() < prob:
                            current_solution = self._copy_routes(new_solution)
                            current_cost = new_cost
                            accept = True
                            score = self.sigma3 if is_new_state else 0
                            self.accepted_solutions_hash.add(sol_hash)
                            self.diag['sa_accept_worse'] += 1
                if not accept:
                    self.diag['sa_reject'] += 1

            if score > 0:
                self.segment_scores[destroy_operator] = self.segment_scores.get(destroy_operator, 0) + score
                self.segment_scores[repair_operator] = self.segment_scores.get(repair_operator, 0) + score
            
            if iteration % self.segment_length == 0:
                self._update_weights()
            
            self.temperature = max(self.min_temperature, self.temperature * self.cooling_rate)
            
            freq = 1000 if max_iterations >= 5000 else 100
            if iteration % freq == 0:
                self.diag['sa_temp_log'].append((iteration, self.temperature))
                print(f"[Iter {iteration:5d}/{max_iterations}] Best = ({best_cost[0]}, {self._format_distance(best_cost[1])})")
        
        self.diag['time_alns_loop'] = time.time() - alns_start
        
        best_solution = self.apply_local_search(best_solution, phase='heavy')
        best_cost = self._calculate_routes_cost(best_solution)
        
        return best_solution, best_cost

    def print_solution(self, routes, total_cost):
        total_demand = sum(self._calculate_route_demand(route) for route in routes)
        bks_ref = SOLOMON_BKS.get(self.dataset_name, None)
        
        print(f"\n[ALNS Finished] Vehicles: {len(routes)} | Distance: {total_cost[1]:.2f} | Demand: {total_demand}")
        if bks_ref:
            d_gap = (total_cost[1] - bks_ref[1]) / bks_ref[1] * 100
            print(f"[BKS Check] Reference: {bks_ref[0]} vehicles, {bks_ref[1]:.2f} dist | Gap: {d_gap:+.2f}%\n")


def main():
    import sys
    dataset_name = sys.argv[1] if len(sys.argv) > 1 else "RC207"
    dataset_name = dataset_name.upper()
    dataset_path = resolve_dataset_path(dataset_name)
    
    solver = VRPTWSolver(dataset_path, dataset_name=dataset_name)
    best_solution, best_cost = solver.solve()
    solver.print_solution(best_solution, best_cost)


if __name__ == "__main__":
    main()
