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
except ImportError:
    from config import WINDOW_SIZE, SOLOMON_BKS, resolve_dataset_path

class LocalSearchMixin:
    def two_opt(self, routes, max_iterations=100):
        improved = True
        iteration = 0
        
        while improved and iteration < max_iterations:
            improved = False
            iteration += 1
            
            for route_idx, route in enumerate(routes):
                if len(route) <= 4:
                    continue
                
                for i in range(1, len(route) - 2):
                    for j in range(i + 2, len(route) - 1):
                        a, b = route[i-1], route[i]
                        c, d = route[j], route[j+1]
                        
                        cost_before = (self.distance_matrix[a][b] + 
                                      self.distance_matrix[c][d])
                        cost_after = (self.distance_matrix[a][c] + 
                                     self.distance_matrix[b][d])
                        
                        if cost_after < cost_before - 0.01:
                            new_route = route[:i] + route[i:j+1][::-1] + route[j+1:]
                            if self._is_route_feasible(new_route):
                                routes[route_idx] = new_route
                                improved = True
                                break
                    if improved:
                        break
        
        return routes

    def _calculate_route_centroid(self, route):
        if len(route) <= 2:
            return self.coordinates_list[0]
        
        total_x = 0.0
        total_y = 0.0
        count = 0
        coords = self.coordinates_list
        for c in route:
            if c != 0:
                xy = coords[c]
                total_x += xy[0]
                total_y += xy[1]
                count += 1
        
        if count == 0:
            return coords[0]
        return (total_x / count, total_y / count)

    def _find_best_insertion_for_route(self, customer, ri, route, cum_times, rd, noise, skip_empty=False):
        if skip_empty and len(route) <= 2:
            return float('inf'), None
        cust_demand = self.demands_list[customer]
        if rd + cust_demand > self.vehicle_capacity:
            return float('inf'), None
        
        cust_dd = self.due_dates_list[customer]
        dm = self.distance_matrix_list
        best_cost = float('inf')
        best_pos = None
        
        for position in range(1, len(route)):
            prev_node = route[position-1]
            next_node = route[position]
            arrival_bound = cum_times[position - 1] + dm[prev_node][customer]
            if arrival_bound > cust_dd:
                continue
            
            cost_increase = (dm[prev_node][customer] +
                            dm[customer][next_node] -
                            dm[prev_node][next_node])
            if noise > 0:
                cost_increase += (random.random() - 0.5) * 2 * noise
            
            if cost_increase < best_cost:
                if self._can_insert_fast(route, position, customer, cum_times):
                    best_cost = cost_increase
                    best_pos = position
        return best_cost, best_pos

    def _get_modified_route_indices(self, old_routes, new_routes):
        old_set = {tuple(r) for r in old_routes if len(r) > 2}
        modified_indices = []
        for ri, route in enumerate(new_routes):
            if len(route) <= 2:
                continue
            if tuple(route) not in old_set:
                modified_indices.append(ri)
        return modified_indices

    def _get_localized_routes(self, routes, modified_indices, num_adjacent=2):
        if not modified_indices:
            return list(range(len(routes)))
            
        target_indices = set(modified_indices)
        other_indices = [i for i in range(len(routes)) if i not in target_indices and len(routes[i]) > 2]
        
        if not other_indices or num_adjacent <= 0:
            return list(target_indices)
            
        centroids = {i: self._calculate_route_centroid(routes[i]) for i in range(len(routes))}
        
        for mi in modified_indices:
            if len(routes[mi]) <= 2:
                continue
            cx, cy = centroids[mi]
            dists = []
            for oi in other_indices:
                ox, oy = centroids[oi]
                dist = (cx - ox)**2 + (cy - oy)**2
                dists.append((dist, oi))
            dists.sort()
            for _, oi in dists[:num_adjacent]:
                target_indices.add(oi)
                
        return list(target_indices)

    def _get_target_indices_for_search(self, old_sol, new_sol, num_adjacent=0):
        modified = self._get_modified_route_indices(old_sol, new_sol)
        if not modified:
            return None
        return self._get_localized_routes(new_sol, modified, num_adjacent)

    def try_eliminate_route(self, routes, max_attempts=50):
        routes_copy = self._copy_routes(routes)
        
        for attempt in range(max_attempts):
            if len(routes_copy) <= 1:
                break
            
            route_sizes = [(i, len(r) - 2) for i, r in enumerate(routes_copy) if len(r) > 2]
            if not route_sizes:
                break
            route_sizes.sort(key=lambda x: x[1])
            
            eliminated = False
            for target_idx, target_size in route_sizes[:6]:
                to_eliminate = routes_copy[target_idx]
                customers = [c for c in to_eliminate if c != 0]
                other_indices = [i for i in range(len(routes_copy)) if i != target_idx]
                
                orderings = [list(customers)]
                for _ in range(min(5, max(1, len(customers)))):
                    shuffled = list(customers)
                    random.shuffle(shuffled)
                    orderings.append(shuffled)
                
                for ordering in orderings:
                    test_routes = self._copy_routes(routes_copy)
                    route_demands = {i: self._calculate_route_demand(test_routes[i]) for i in other_indices}
                    route_cum_times = {i: self._precompute_route_times(test_routes[i]) for i in other_indices}
                    
                    if self._try_insert_all(test_routes, ordering, target_idx, other_indices, route_demands, route_cum_times):
                        routes_copy = test_routes
                        routes_copy.pop(target_idx)
                        eliminated = True
                        break
                
                if eliminated:
                    break
                
                if target_size <= 10:
                    result = self._try_ejection_elimination(routes_copy, target_idx, other_indices)
                    if result is not None:
                        routes_copy = result
                        eliminated = True
                        break
            
            if not eliminated:
                break
        
        return routes_copy

    def _try_insert_all(self, test_routes, customers, skip_idx, target_indices, route_demands, route_cum_times):
        dm = self.distance_matrix_list
        for customer in customers:
            best_ri, best_pos, best_cost = None, None, float('inf')
            cust_demand = self.demands_list[customer]
            
            for ri in target_indices:
                route = test_routes[ri]
                if route_demands[ri] + cust_demand > self.vehicle_capacity:
                    continue
                cum_times = route_cum_times[ri]
                for pos in range(1, len(route)):
                    prev_n, next_n = route[pos-1], route[pos]
                    cost = dm[prev_n][customer] + dm[customer][next_n] - dm[prev_n][next_n]
                    if cost < best_cost:
                        if self._can_insert_fast(route, pos, customer, cum_times):
                            best_cost = cost
                            best_ri = ri
                            best_pos = pos
            
            if best_ri is not None:
                test_routes[best_ri].insert(best_pos, customer)
                route_demands[best_ri] += cust_demand
                route_cum_times[best_ri] = self._precompute_route_times(test_routes[best_ri])
            else:
                return False
        return True

    def _try_ejection_elimination(self, routes, target_idx, other_indices):
        target_customers = [c for c in routes[target_idx] if c != 0]
        
        for attempt in range(8):
            test_routes = self._copy_routes(routes)
            route_demands = {i: self._calculate_route_demand(test_routes[i]) for i in other_indices}
            route_cum_times = {i: self._precompute_route_times(test_routes[i]) for i in other_indices}
            
            ordering = list(target_customers)
            random.shuffle(ordering)
            
            all_placed = True
            for cust in ordering:
                placed = self._insert_customer_best(test_routes, cust, other_indices, route_demands, route_cum_times)
                
                if not placed:
                    placed = self._try_eject_swap(test_routes, cust, other_indices, route_demands, route_cum_times)
                
                if not placed and len(target_customers) <= 8:
                    placed = self._try_deep_ejection(test_routes, cust, other_indices, route_demands, route_cum_times, max_depth=2)
                
                if not placed:
                    all_placed = False
                    break
            
            if all_placed:
                test_routes.pop(target_idx)
                test_routes = [r for r in test_routes if len(r) > 2]
                return test_routes
        
        return None

    def _insert_customer_best(self, routes, customer, other_indices, route_demands, route_cum_times):
        best_ri, best_pos, best_cost = None, None, float('inf')
        cust_demand = self.demands_list[customer]
        dm = self.distance_matrix_list
        for ri in other_indices:
            route = routes[ri]
            if route_demands[ri] + cust_demand > self.vehicle_capacity:
                continue
            cum_times = route_cum_times[ri]
            for pos in range(1, len(route)):
                prev_n, next_n = route[pos-1], route[pos]
                cost = dm[prev_n][customer] + dm[customer][next_n] - dm[prev_n][next_n]
                if cost < best_cost:
                    if self._can_insert_fast(route, pos, customer, cum_times):
                        best_cost = cost
                        best_ri = ri
                        best_pos = pos
        
        if best_ri is not None:
            routes[best_ri].insert(best_pos, customer)
            route_demands[best_ri] += cust_demand
            route_cum_times[best_ri] = self._precompute_route_times(routes[best_ri])
            return True
        return False

    def _try_eject_swap(self, routes, customer, other_indices, route_demands, route_cum_times):
        candidates = []
        cust_demand = self.demands_list[customer]
        for ri in other_indices:
            route = routes[ri]
            dem = route_demands[ri]
            for ep in range(1, len(route) - 1):
                eject_c = route[ep]
                if dem - self.demands_list[eject_c] + cust_demand > self.vehicle_capacity:
                    continue
                candidates.append((ri, ep, eject_c))
        
        if len(candidates) > 35:
            random.shuffle(candidates)
            candidates = candidates[:35]
            
        for ri, ep, eject_c in candidates:
            route = routes[ri]
            trial_route = route[:ep] + route[ep+1:]
            trial_cum_times = self._precompute_route_times(trial_route)
            
            for ins_pos in range(1, len(trial_route)):
                if self._can_insert_fast(trial_route, ins_pos, customer, trial_cum_times):
                    new_route = trial_route[:ins_pos] + [customer] + trial_route[ins_pos:]
                    
                    other_ri = [idx for idx in other_indices if idx != ri]
                    old_route = routes[ri]
                    old_dem = route_demands[ri]
                    old_cum = route_cum_times[ri]
                    
                    routes[ri] = new_route
                    route_demands[ri] = old_dem - self.demands_list[eject_c] + cust_demand
                    route_cum_times[ri] = self._precompute_route_times(new_route)
                    
                    if self._insert_customer_best(routes, eject_c, other_ri, route_demands, route_cum_times):
                        return True
                    
                    for oi in other_ri:
                        if eject_c in routes[oi]:
                            routes[oi].remove(eject_c)
                            route_demands[oi] -= self.demands_list[eject_c]
                            route_cum_times[oi] = self._precompute_route_times(routes[oi])
                            break
                    routes[ri] = old_route
                    route_demands[ri] = old_dem
                    route_cum_times[ri] = old_cum
        return False

    def _try_deep_ejection(self, routes, customer, other_indices, route_demands, route_cum_times, max_depth=2):
        candidates = []
        cust_demand = self.demands_list[customer]
        for ri in other_indices:
            route = routes[ri]
            dem = route_demands[ri]
            for ep in range(1, len(route) - 1):
                eject_c1 = route[ep]
                if dem - self.demands_list[eject_c1] + cust_demand > self.vehicle_capacity:
                    continue
                candidates.append((ri, ep, eject_c1))
        
        if len(candidates) > 60:
            random.shuffle(candidates)
            candidates = candidates[:60]
            
        for ri, ep, eject_c1 in candidates:
            route = routes[ri]
            trial_route = route[:ep] + route[ep+1:]
            trial_cum_times = self._precompute_route_times(trial_route)
            
            for ins_pos in range(1, len(trial_route)):
                if self._can_insert_fast(trial_route, ins_pos, customer, trial_cum_times):
                    new_route = trial_route[:ins_pos] + [customer] + trial_route[ins_pos:]
                    
                    old_route = routes[ri]
                    old_dem = route_demands[ri]
                    old_cum = route_cum_times[ri]
                    
                    routes[ri] = new_route
                    route_demands[ri] = old_dem - self.demands_list[eject_c1] + cust_demand
                    route_cum_times[ri] = self._precompute_route_times(new_route)
                    
                    other_ri = [idx for idx in other_indices if idx != ri]
                    if self._try_eject_swap(routes, eject_c1, other_ri, route_demands, route_cum_times):
                        return True
                    
                    routes[ri] = old_route
                    route_demands[ri] = old_dem
                    route_cum_times[ri] = old_cum
        
        return False

    def _try_deeper_ejection(self, routes, customer, other_indices, route_demands, route_cum_times):
        candidates = []
        cust_demand = self.demands_list[customer]
        for ri in other_indices:
            route = routes[ri]
            dem = route_demands[ri]
            for ep in range(1, len(route) - 1):
                eject_c1 = route[ep]
                if dem - self.demands_list[eject_c1] + cust_demand > self.vehicle_capacity:
                    continue
                candidates.append((ri, ep, eject_c1))
        
        if len(candidates) > 40:
            random.shuffle(candidates)
            candidates = candidates[:40]
            
        for ri, ep, eject_c1 in candidates:
            route = routes[ri]
            trial_route = route[:ep] + route[ep+1:]
            trial_cum_times = self._precompute_route_times(trial_route)
            
            for ins_pos in range(1, len(trial_route)):
                if self._can_insert_fast(trial_route, ins_pos, customer, trial_cum_times):
                    new_route = trial_route[:ins_pos] + [customer] + trial_route[ins_pos:]
                    
                    old_route = routes[ri]
                    old_dem = route_demands[ri]
                    old_cum = route_cum_times[ri]
                    
                    routes[ri] = new_route
                    route_demands[ri] = old_dem - self.demands_list[eject_c1] + cust_demand
                    route_cum_times[ri] = self._precompute_route_times(new_route)
                    
                    other_ri = [idx for idx in other_indices if idx != ri]
                    if self._try_deep_ejection(routes, eject_c1, other_ri, route_demands, route_cum_times):
                        return True
                    
                    routes[ri] = old_route
                    route_demands[ri] = old_dem
                    route_cum_times[ri] = old_cum
        
        return False

    def relocate(self, routes, max_iterations=20, target_route_indices=None):
        improved = True
        iteration = 0
        dm = self.distance_matrix_list
        demands = self.demands_list
        
        route_demands = [self._calculate_route_demand(r) for r in routes]
        route_times = [self._precompute_route_times(r) for r in routes]
        
        while improved and iteration < max_iterations:
            improved = False
            iteration += 1
            if not routes or len(routes) <= 1:
                break
            route_idxs = target_route_indices if target_route_indices is not None else list(range(len(routes)))
            
            centroids = [self._calculate_route_centroid(r) for r in routes]
            
            for route_idx in route_idxs:
                if route_idx >= len(routes):
                    continue
                route = routes[route_idx]
                if len(route) <= 3:
                    continue
                
                cx, cy = centroids[route_idx]
                dists = []
                for j in route_idxs:
                    if j != route_idx and j < len(routes):
                        ox, oy = centroids[j]
                        d = (cx - ox)**2 + (cy - oy)**2
                        dists.append((d, j))
                dists.sort()
                
                n_limit = len(routes) if self.in_feasibility_search else 4
                near_routes = [idx for _, idx in dists[:n_limit]]
                
                for pos in range(1, len(route) - 1):
                    customer = route[pos]
                    remove_saving = (dm[route[pos-1]][customer] + 
                                    dm[customer][route[pos+1]] -
                                    dm[route[pos-1]][route[pos+1]])
                    found = False
                    for target_idx in near_routes:
                        if target_idx >= len(routes):
                            continue
                        target_route = routes[target_idx]
                        
                        is_close = False
                        if self.in_feasibility_search or len(target_route) <= 15:
                            is_close = True
                        else:
                            for node in target_route:
                                if node != 0 and node in self.k_nearest[customer]:
                                    is_close = True
                                    break
                        if not is_close:
                            continue
                        
                        if route_demands[target_idx] + demands[customer] > self.vehicle_capacity:
                            continue
                        
                        for t_pos in range(1, len(target_route)):
                            insert_cost = (dm[target_route[t_pos-1]][customer] +
                                         dm[customer][target_route[t_pos]] -
                                         dm[target_route[t_pos-1]][target_route[t_pos]])
                            saving = remove_saving - insert_cost
                            if saving > 0.01:
                                if self._can_insert_fast(target_route, t_pos, customer, route_times[target_idx]):
                                    new_route1 = route[:pos] + route[pos+1:]
                                    new_route2 = target_route[:t_pos] + [customer] + target_route[t_pos:]
                                    
                                    routes[route_idx] = new_route1
                                    routes[target_idx] = new_route2
                                    
                                    route_demands[route_idx] -= demands[customer]
                                    route_demands[target_idx] += demands[customer]
                                    
                                    route_times[route_idx] = self._precompute_route_times(new_route1)
                                    route_times[target_idx] = self._precompute_route_times(new_route2)
                                    
                                    centroids[route_idx] = self._calculate_route_centroid(new_route1)
                                    centroids[target_idx] = self._calculate_route_centroid(new_route2)
                                    
                                    improved = True
                                    found = True
                                    break
                        if found:
                            break
                    if found:
                        break
            
            new_routes = []
            new_demands = []
            new_times = []
            new_target_indices = []
            for i, r in enumerate(routes):
                if len(r) > 2:
                    if target_route_indices is not None and i in target_route_indices:
                        new_target_indices.append(len(new_routes))
                    new_routes.append(r)
                    new_demands.append(route_demands[i])
                    new_times.append(route_times[i])
            routes = new_routes
            route_demands = new_demands
            route_times = new_times
            if target_route_indices is not None:
                target_route_indices[:] = new_target_indices
                
        return routes

    def swap_customers(self, routes, max_iterations=20, target_route_indices=None):
        improved = True
        iteration = 0
        dm = self.distance_matrix_list
        demands = self.demands_list
        
        route_demands = [self._calculate_route_demand(r) for r in routes]
        
        while improved and iteration < max_iterations:
            improved = False
            iteration += 1
            route_idxs = target_route_indices if target_route_indices is not None else list(range(len(routes)))
            
            centroids = [self._calculate_route_centroid(r) for r in routes]
            
            for ri in route_idxs:
                if ri >= len(routes):
                    continue
                route_i = routes[ri]
                if len(route_i) <= 3:
                    continue
                
                cx, cy = centroids[ri]
                dists = []
                for rj in route_idxs:
                    if rj != ri and rj < len(routes):
                        ox, oy = centroids[rj]
                        d = (cx - ox)**2 + (cy - oy)**2
                        dists.append((d, rj))
                dists.sort()
                
                n_limit = len(routes) if self.in_feasibility_search else 4
                near_routes = [idx for _, idx in dists[:n_limit]]
                
                found = False
                for rj in near_routes:
                    if rj >= len(routes):
                        continue
                    route_j = routes[rj]
                    if len(route_j) <= 3:
                        continue
                    
                    for pi in range(1, len(route_i) - 1):
                        ci = route_i[pi]
                        prev_i, next_i = route_i[pi-1], route_i[pi+1]
                        
                        for pj in range(1, len(route_j) - 1):
                            cj = route_j[pj]
                            prev_j, next_j = route_j[pj-1], route_j[pj+1]
                            
                            if not self.in_feasibility_search and (len(route_i) > 15 or len(route_j) > 15):
                                if cj not in self.k_nearest[ci] and ci not in self.k_nearest[cj]:
                                    continue
                            
                            di = route_demands[ri] - demands[ci] + demands[cj]
                            dj = route_demands[rj] - demands[cj] + demands[ci]
                            if di > self.vehicle_capacity or dj > self.vehicle_capacity:
                                continue
                            
                            cost_delta_i = dm[prev_i][cj] + dm[cj][next_i] - (dm[prev_i][ci] + dm[ci][next_i])
                            cost_delta_j = dm[prev_j][ci] + dm[ci][next_j] - (dm[prev_j][cj] + dm[cj][next_j])
                            
                            if cost_delta_i + cost_delta_j < -0.01:
                                new_ri = route_i[:pi] + [cj] + route_i[pi+1:]
                                new_rj = route_j[:pj] + [ci] + route_j[pj+1:]
                                
                                if self._is_route_feasible(new_ri) and self._is_route_feasible(new_rj):
                                    routes[ri] = new_ri
                                    routes[rj] = new_rj
                                    
                                    route_demands[ri] = di
                                    route_demands[rj] = dj
                                    
                                    centroids[ri] = self._calculate_route_centroid(new_ri)
                                    centroids[rj] = self._calculate_route_centroid(new_rj)
                                    
                                    improved = True
                                    found = True
                                    break
                        if found:
                            break
                    if found:
                        break
        return routes

    def or_opt(self, routes, max_iterations=50, target_route_indices=None, window_size=WINDOW_SIZE):
        improved = True
        iteration = 0
        dm = self.distance_matrix_list
        
        while improved and iteration < max_iterations:
            improved = False
            iteration += 1
            route_idxs = target_route_indices if target_route_indices is not None else list(range(len(routes)))
            for route_idx in route_idxs:
                if route_idx >= len(routes):
                    continue
                route = routes[route_idx]
                if len(route) <= 4:
                    continue
                best_saving = -0.01
                best_move = None
                for seg_len in [1, 2, 3]:
                    for i in range(1, len(route) - 1 - seg_len + 1):
                        seg = route[i:i+seg_len]
                        remove_cost = (dm[route[i-1]][route[i]] +
                                      dm[route[i+seg_len-1]][route[i+seg_len]] -
                                      dm[route[i-1]][route[i+seg_len]])
                        remaining = route[:i] + route[i+seg_len:]
                        min_j = max(1, i - window_size)
                        max_j = min(len(remaining), i + window_size + 1)
                        for j in range(min_j, max_j):
                            insert_cost = (dm[remaining[j-1]][seg[0]] +
                                         dm[seg[-1]][remaining[j]] -
                                         dm[remaining[j-1]][remaining[j]])
                            saving = remove_cost - insert_cost
                            if saving > best_saving:
                                test_route = remaining[:j] + seg + remaining[j:]
                                if self._is_route_tw_feasible(test_route):
                                    best_saving = saving
                                    best_move = (route_idx, test_route)
                if best_move:
                    routes[best_move[0]] = best_move[1]
                    improved = True
        return routes

    def cross_or_opt(self, routes, max_iterations=20, target_route_indices=None):
        improved = True
        iteration = 0
        dm = self.distance_matrix_list
        demands = self.demands_list
        
        route_demands = [self._calculate_route_demand(r) for r in routes]
        
        while improved and iteration < max_iterations:
            improved = False
            iteration += 1
            route_idxs = target_route_indices if target_route_indices is not None else list(range(len(routes)))
            
            centroids = [self._calculate_route_centroid(r) for r in routes]
            
            for ri in route_idxs:
                if ri >= len(routes):
                    continue
                route_i = routes[ri]
                if len(route_i) <= 3:
                    continue
                
                cx, cy = centroids[ri]
                dists = []
                for rj in route_idxs:
                    if rj != ri and rj < len(routes):
                        ox, oy = centroids[rj]
                        d = (cx - ox)**2 + (cy - oy)**2
                        dists.append((d, rj))
                dists.sort()
                
                n_limit = len(routes) if self.in_feasibility_search else 4
                near_routes = [idx for _, idx in dists[:n_limit]]
                
                found = False
                for seg_len in [2, 3, 1]:
                    for pi in range(1, len(route_i) - seg_len):
                        seg = route_i[pi:pi+seg_len]
                        seg_demand = sum(demands[c] for c in seg)
                        
                        remove_cost = (
                            dm[route_i[pi-1]][route_i[pi]] +
                            dm[route_i[pi+seg_len-1]][route_i[pi+seg_len]] -
                            dm[route_i[pi-1]][route_i[pi+seg_len]]
                        )
                        
                        for rj in near_routes:
                            if rj >= len(routes):
                                continue
                            route_j = routes[rj]
                            
                            is_close = False
                            if self.in_feasibility_search or len(route_j) <= 15:
                                is_close = True
                            else:
                                for node in route_j:
                                    if node != 0 and (node in self.k_nearest[seg[0]] or node in self.k_nearest[seg[-1]]):
                                        is_close = True
                                        break
                            if not is_close:
                                continue
                                
                            if route_demands[rj] + seg_demand > self.vehicle_capacity:
                                continue
                            
                            for pj in range(1, len(route_j)):
                                insert_cost = (
                                    dm[route_j[pj-1]][seg[0]] +
                                    dm[seg[-1]][route_j[pj]] -
                                    dm[route_j[pj-1]][route_j[pj]]
                                )
                                
                                saving = remove_cost - insert_cost
                                if saving > 0.01:
                                    new_ri = route_i[:pi] + route_i[pi+seg_len:]
                                    new_rj = route_j[:pj] + seg + route_j[pj:]
                                    
                                    if self._is_route_tw_feasible(new_rj):
                                        routes[ri] = new_ri
                                        routes[rj] = new_rj
                                        
                                        route_demands[ri] -= seg_demand
                                        route_demands[rj] += seg_demand
                                        
                                        centroids[ri] = self._calculate_route_centroid(new_ri)
                                        centroids[rj] = self._calculate_route_centroid(new_rj)
                                        
                                        improved = True
                                        found = True
                                        break
                            if found:
                                break
                        if found:
                            break
                    if found:
                        break
                        
            new_routes = []
            new_demands = []
            new_target_indices = []
            for i, r in enumerate(routes):
                if len(r) > 2:
                    if target_route_indices is not None and i in target_route_indices:
                        new_target_indices.append(len(new_routes))
                    new_routes.append(r)
                    new_demands.append(route_demands[i])
            routes = new_routes
            route_demands = new_demands
            if target_route_indices is not None:
                target_route_indices[:] = new_target_indices
        return routes

    def _two_opt_pass(self, routes, max_passes=15, target_route_indices=None, window_size=WINDOW_SIZE):
        dm = self.distance_matrix
        route_idxs = target_route_indices if target_route_indices is not None else list(range(len(routes)))
        for route_idx in route_idxs:
            if route_idx >= len(routes):
                continue
            route = routes[route_idx]
            if len(route) <= 4: continue
            for _pass in range(max_passes):
                imp = False
                for i in range(1, len(route) - 2):
                    max_j = min(len(route) - 1, i + 2 + window_size)
                    for j in range(i + 2, max_j):
                        cd = dm[route[i-1]][route[i]] + dm[route[j]][route[j+1]]
                        nd = dm[route[i-1]][route[j]] + dm[route[i]][route[j+1]]
                        if nd < cd - 0.01:
                            test_route = route[:i] + route[i:j+1][::-1] + route[j+1:]
                            if self._is_route_tw_feasible(test_route):
                                route[:] = test_route
                                imp = True
                                break
                    if imp: break
                if not imp: break
        return routes

    def _vnd_light(self, routes, target_route_indices=None):
        neighborhoods = [
            lambda r, t: self._two_opt_pass(r, max_passes=5, target_route_indices=t),
            lambda r, t: self.or_opt(r, max_iterations=4, target_route_indices=t),
            lambda r, t: self.relocate(r, max_iterations=4, target_route_indices=t),
            lambda r, t: self.swap_customers(r, max_iterations=2, target_route_indices=t),
        ]
        k = 0
        while k < len(neighborhoods):
            t_copy = list(target_route_indices) if target_route_indices is not None else None
            new_routes = neighborhoods[k](self._copy_routes(routes), t_copy)
            if self._calculate_routes_cost(new_routes) < self._calculate_routes_cost(routes):
                routes = new_routes
                if target_route_indices is not None and t_copy is not None:
                    target_route_indices[:] = t_copy
                k = 0
            else:
                k += 1
        return routes

    def _vnd_heavy(self, routes, target_route_indices=None):
        active_routes = [r for r in routes if len(r) > 2]
        avg_len = (self.customers - 1) / max(1, len(active_routes))
        
        passes_2opt = 5 if avg_len >= 20 else 25
        iter_or = 5 if avg_len >= 20 else 20
        iter_cross = 4 if avg_len >= 20 else 15
        iter_reloc = 5 if avg_len >= 20 else 15
        iter_swap = 3 if avg_len >= 20 else 10
        
        neighborhoods = [
            lambda r, t: self._two_opt_pass(r, max_passes=passes_2opt, target_route_indices=t),
            lambda r, t: self.or_opt(r, max_iterations=iter_or, target_route_indices=t),
            lambda r, t: self.cross_or_opt(r, max_iterations=iter_cross, target_route_indices=t),
            lambda r, t: self.relocate(r, max_iterations=iter_reloc, target_route_indices=t),
            lambda r, t: self.swap_customers(r, max_iterations=iter_swap, target_route_indices=t),
        ]
        k = 0
        while k < len(neighborhoods):
            t_copy = list(target_route_indices) if target_route_indices is not None else None
            new_routes = neighborhoods[k](self._copy_routes(routes), t_copy)
            if self._calculate_routes_cost(new_routes) < self._calculate_routes_cost(routes):
                routes = new_routes
                if target_route_indices is not None and t_copy is not None:
                    target_route_indices[:] = t_copy
                k = 0
            else:
                k += 1
        return routes

    def apply_local_search(self, routes, phase='intensification', target_route_indices=None):
        # Tắt VND Local Search
        return routes

    def _smart_route_removal(self, routes, strategy='smallest'):
        routes_copy = self._copy_routes(routes)
        if len(routes_copy) <= 1:
            return routes_copy, []
        
        route_sizes = [(i, len(r) - 2) for i, r in enumerate(routes_copy) if len(r) > 2]
        if not route_sizes:
            return routes_copy, []
        
        if strategy == 'smallest':
            route_sizes.sort(key=lambda x: x[1])
            target_idx = route_sizes[0][0]
        elif strategy == 'second_smallest' and len(route_sizes) > 1:
            route_sizes.sort(key=lambda x: x[1])
            target_idx = route_sizes[1][0]
        elif strategy == 'lowest_util':
            utils = [(i, self._calculate_route_demand(r) / self.vehicle_capacity) 
                     for i, r in enumerate(routes_copy) if len(r) > 2]
            utils.sort(key=lambda x: x[1])
            target_idx = utils[0][0]
        else:
            isolation_scores = []
            for i, route_i in enumerate(routes_copy):
                if len(route_i) <= 2:
                    continue
                centroid_i = self._calculate_route_centroid(route_i)
                min_dist = float('inf')
                for j, route_j in enumerate(routes_copy):
                    if i != j and len(route_j) > 2:
                        centroid_j = self._calculate_route_centroid(route_j)
                        dx = centroid_i[0] - centroid_j[0]
                        dy = centroid_i[1] - centroid_j[1]
                        dist = math.sqrt(dx*dx + dy*dy)
                        min_dist = min(min_dist, dist)
                isolation_scores.append((min_dist, i))
            isolation_scores.sort(reverse=True)
            target_idx = isolation_scores[0][1] if isolation_scores else 0
        
        request_bank = [c for c in routes_copy[target_idx] if c != 0]
        routes_copy.pop(target_idx)
        return routes_copy, request_bank

    def _print_minimization_diff(self, initial_routes, final_routes):
        return

    def _vehicle_minimization_phase(self, routes, max_phase_iterations=25000):
        self.in_feasibility_search = True
        best_routes = self._copy_routes(routes)
        best_cost = self._calculate_routes_cost(best_routes)
        
        max_total_attempts = 15
        feas_iterations_per_attempt = 2500
        phase_start = time.time()
        attempt = 0
        
        print(f"\n[VehicleMin] Starting Vehicle Minimization Phase (Cumulative 15 Attempts Max x 2,500 Fixed Iters/Attempt)...")
        print(f"[VehicleMin] Initial Vehicles: {best_cost[0]}")
        
        bks_vehicles = None
        if self.dataset_name in SOLOMON_BKS:
            bks_vehicles = SOLOMON_BKS[self.dataset_name][0]

        while attempt < max_total_attempts:
            if bks_vehicles is not None and best_cost[0] <= bks_vehicles:
                print(f"[VehicleMin] BKS TARGET REACHED: Best solution reached {best_cost[0]} vehicles (BKS = {bks_vehicles} vehicles). "
                      f"Immediately stopping Vehicle Minimization Phase to transition to Phase 2 (Distance Optimization).")
                break
                
            target_v = best_cost[0] - 1
            if target_v <= 0:
                break
                
            total_demand = sum(self.demands)
            if total_demand > target_v * self.vehicle_capacity:
                print(f"[VehicleMin] Capacity Bound Check: Target {target_v} vehicles mathematically impossible "
                      f"(Demand {total_demand:.1f} > Fleet Capacity {target_v * self.vehicle_capacity:.1f}). Stopping reduction.")
                break
            
            attempt += 1
            print(f"\n[VehicleMin] Attempt {attempt}/{max_total_attempts}: Attempting reduction to {target_v} vehicles (max {feas_iterations_per_attempt} iters)...")
            
            rebuilt_feas, unassigned_feas = self._feasibility_search(
                best_routes, target_v, max_iterations=feas_iterations_per_attempt)
            
            if len(unassigned_feas) == 0:
                rebuilt_feas = self.apply_local_search(rebuilt_feas, phase='heavy')
                feas_cost = self._calculate_routes_cost(rebuilt_feas)
                best_routes = self._copy_routes(rebuilt_feas)
                best_cost = feas_cost
                print(f"[VehicleMin] Attempt {attempt}/{max_total_attempts}: SUCCESS via Feasibility Search -> Reduced to Vehicles={best_cost[0]}, Distance={best_cost[1]:.2f}")
                if bks_vehicles is not None and best_cost[0] <= bks_vehicles:
                    print(f"[VehicleMin] BKS TARGET REACHED ({best_cost[0]} <= {bks_vehicles}). Transitioning immediately to Phase 2!")
                    break
                continue
            else:
                print(f"  [VehicleMin] Attempt {attempt}/{max_total_attempts}: Feasibility Search failed ({len(unassigned_feas)} unassigned requests remaining).")
            
            improved = False
            for strat in ['smallest', 'lowest_util', 'isolated']:
                routes_sq, bank_sq = self._smart_route_removal(best_routes, strategy=strat)
                if not bank_sq:
                    continue
                for k_val in [3, 2]:
                    rebuilt, unassigned = self.regret_k_enhanced(
                        routes_sq, bank_sq, k=k_val, noise=0.0, allow_new_route=False)
                    if len(unassigned) == 0:
                        rebuilt = self.apply_local_search(rebuilt, phase='heavy')
                        sq_cost = self._calculate_routes_cost(rebuilt)
                        best_routes = self._copy_routes(rebuilt)
                        best_cost = sq_cost
                        improved = True
                        print(f"[VehicleMin] Attempt {attempt}/{max_total_attempts}: SUCCESS via '{strat}' Smart Removal -> Reduced to Vehicles={best_cost[0]}, Distance={best_cost[1]:.2f}")
                        break
                if improved:
                    break
            if improved:
                continue
                
            ejection_result = self.try_eliminate_route(best_routes, max_attempts=30)
            ejection_result = self.apply_local_search(ejection_result, phase='heavy')
            ej_cost = self._calculate_routes_cost(ejection_result)
            if ej_cost[0] < best_cost[0]:
                best_routes = self._copy_routes(ejection_result)
                best_cost = ej_cost
                print(f"[VehicleMin] Attempt {attempt}/{max_total_attempts}: SUCCESS via Ejection Chain -> Reduced to Vehicles={best_cost[0]}, Distance={best_cost[1]:.2f}")
                continue
        
        elapsed = time.time() - phase_start
        print(f"[VehicleMin] Vehicle Minimization complete in {elapsed:.1f}s ({attempt}/{max_total_attempts} total attempts used) | Final Vehicles: {best_cost[0]}, Distance: {best_cost[1]:.2f}")
        self.in_feasibility_search = False
        return best_routes

    def _feasibility_search(self, routes, target_vehicles, max_iterations=2500, deadline=None):
        total_demand = sum(self.demands)
        if total_demand > target_vehicles * self.vehicle_capacity:
            unassigned_nodes = [c for r in routes for c in r if c != 0]
            return routes, unassigned_nodes

        self.in_feasibility_search = True
        routes_copy = self._copy_routes(routes)
        unassigned = []
        
        while len(routes_copy) > target_vehicles:
            route_sizes = [(i, len(r) - 2) for i, r in enumerate(routes_copy) if len(r) > 2]
            route_sizes.sort(key=lambda x: x[1])
            if random.random() < 0.5:
                target_idx = route_sizes[0][0]
            else:
                top_k = min(3, len(route_sizes))
                target_idx = random.choice(route_sizes[:top_k])[0]
            unassigned.extend([c for c in routes_copy[target_idx] if c != 0])
            routes_copy.pop(target_idx)
            
        current_routes = self._copy_routes(routes_copy)
        current_unassigned = list(unassigned)
        
        best_routes = self._copy_routes(current_routes)
        best_unassigned = list(current_unassigned)
        best_unassigned_len = len(best_unassigned)
        best_dist = self._calculate_routes_cost(best_routes)[1]
        
        temp = 2.0
        cooling_rate = 0.995
        
        destroy_operators = ['targeted', 'random', 'shaw', 'worst', 'cluster', 'route', 'intertwined', 'temporal_bottleneck', 'slack_based']
        
        for iteration in range(1, max_iterations + 1):
            if best_unassigned_len == 0:
                break
                
            if deadline and time.time() > deadline:
                print(f"    [Feasibility] Deadline reached during search at iteration {iteration}")
                break
                
            current_cooling_rate = cooling_rate
            current_noise_scale = 0.3
            if best_unassigned_len <= 5:
                current_cooling_rate = 0.998
                current_noise_scale = 0.6
                
            temp_routes = self._copy_routes(current_routes)
            temp_unassigned = list(current_unassigned)
            
            total_served = sum(len(r) - 2 for r in temp_routes if len(r) > 2)
            if best_unassigned_len <= 2:
                k = random.randint(4, 8)
            elif best_unassigned_len <= 4:
                k = random.randint(6, 12)
            else:
                k = max(8, min(30, int(total_served * random.uniform(0.15, 0.25))))
            
            destroyed = []
            
            if temp_unassigned and random.random() < 0.4:
                op = 'slack_based' if random.random() < 0.5 else 'targeted'
            else:
                op = random.choice(destroy_operators)
            
            if op == 'targeted' and temp_unassigned:
                served_custs = [c for r in temp_routes for c in r if c != 0]
                if served_custs:
                    relation_scores = []
                    for sc in served_custs:
                        min_score = float('inf')
                        for uc in temp_unassigned:
                            dist = self.distance_matrix[uc][sc]
                            time_diff = abs(self.ready_times[uc] - self.ready_times[sc])
                            time_weight = 1.0
                            score = dist + time_weight * time_diff
                            if score < min_score:
                                min_score = score
                        relation_scores.append((min_score, sc))
                    
                    relation_scores.sort()
                    to_remove_count = min(k, len(relation_scores))
                    to_remove = []
                    for _ in range(to_remove_count):
                        if not relation_scores:
                            break
                        idx = int(random.random()**1.5 * len(relation_scores))
                        sc = relation_scores.pop(idx)[1]
                        to_remove.append(sc)
                    
                    for sc in to_remove:
                        for r in temp_routes:
                            if sc in r:
                                r.remove(sc)
                                destroyed.append(sc)
                                break
            elif op == 'random':
                temp_routes, destroyed = self.random_removal(temp_routes, k=k)
            elif op == 'shaw':
                temp_routes, destroyed = self.shaw_removal(temp_routes, k=k)
            elif op == 'worst':
                temp_routes, destroyed = self.worst_removal(temp_routes, k=k)
            elif op == 'cluster':
                temp_routes, destroyed = self.cluster_removal(temp_routes, k=k)
            elif op == 'intertwined':
                temp_routes, destroyed = self.intertwined_removal(temp_routes, k=k)
            elif op == 'temporal_bottleneck':
                temp_routes, destroyed = self.temporal_bottleneck_removal(temp_routes, k=k)
            elif op == 'slack_based':
                temp_routes, destroyed = self.slack_based_removal(temp_routes, temp_unassigned, k=k)
            else:
                num_to_remove = random.randint(1, 2)
                temp_routes, destroyed = self.route_removal(temp_routes, num_routes=num_to_remove)
                
            temp_unassigned.extend(destroyed)
            while len(temp_routes) < target_vehicles:
                temp_routes.append([0, 0])
                
            random.shuffle(temp_unassigned)
            
            noise_val = self.max_noise * random.uniform(0.0, current_noise_scale)
            
            best_rebuilt_routes = None
            best_rebuilt_unassigned = None
            min_unassigned_count = float('inf')
            
            for rebuild_op in ['regret3', 'regret2', 'greedy']:
                routes_try = self._copy_routes(temp_routes)
                unassigned_try = list(temp_unassigned)
                
                if rebuild_op == 'regret3':
                    routes_try, unassigned_try = self.regret_k_enhanced(
                        routes_try, unassigned_try, k=3, noise=noise_val, allow_new_route=False)
                elif rebuild_op == 'regret2':
                    routes_try, unassigned_try = self.regret_k_enhanced(
                        routes_try, unassigned_try, k=2, noise=noise_val, allow_new_route=False)
                else:
                    routes_try, unassigned_try = self.greedy_insert_enhanced(
                        routes_try, unassigned_try, noise=noise_val, allow_new_route=False)
                
                if len(unassigned_try) < min_unassigned_count:
                    min_unassigned_count = len(unassigned_try)
                    best_rebuilt_routes = routes_try
                    best_rebuilt_unassigned = unassigned_try
                    if min_unassigned_count == 0:
                        break
            
            temp_routes = best_rebuilt_routes
            temp_unassigned = best_rebuilt_unassigned
            
            if temp_unassigned:
                still_unassigned = []
                other_indices = list(range(len(temp_routes)))
                route_demands = {ri: self._calculate_route_demand(temp_routes[ri]) for ri in other_indices}
                route_cum_times = {ri: self._precompute_route_times(temp_routes[ri]) for ri in other_indices}
                
                for cust in temp_unassigned:
                    placed = self._try_eject_swap(temp_routes, cust, other_indices, route_demands, route_cum_times)
                    if not placed and len(temp_unassigned) <= 4:
                        placed = self._try_deep_ejection(temp_routes, cust, other_indices, route_demands, route_cum_times)
                    if not placed and len(temp_unassigned) <= 3:
                        placed = self._try_deeper_ejection(temp_routes, cust, other_indices, route_demands, route_cum_times)
                    if not placed:
                        still_unassigned.append(cust)
                temp_unassigned = still_unassigned
            
            ls_freq = 10 if best_unassigned_len <= 2 else 30
            if iteration % ls_freq == 0 and len(temp_unassigned) <= len(current_unassigned):
                target_idxs = self._get_target_indices_for_search(current_routes, temp_routes, num_adjacent=1)
                if best_unassigned_len <= 2:
                    temp_routes = self._vnd_heavy(temp_routes, target_route_indices=target_idxs)
                else:
                    temp_routes = self._vnd_light(temp_routes, target_route_indices=target_idxs)
                while len(temp_routes) < target_vehicles:
                    temp_routes.append([0, 0])
                
            new_unassigned_len = len(temp_unassigned)
            
            accept = False
            if new_unassigned_len < len(current_unassigned):
                accept = True
            elif new_unassigned_len == len(current_unassigned):
                accept = True
            else:
                delta = new_unassigned_len - len(current_unassigned)
                prob = math.exp(-delta / temp)
                if random.random() < prob:
                    accept = True
                    
            if accept:
                current_routes = temp_routes
                current_unassigned = temp_unassigned
                
            new_dist = self._calculate_routes_cost(temp_routes)[1]
            if new_unassigned_len < best_unassigned_len or (
                new_unassigned_len == best_unassigned_len and new_dist < best_dist):
                best_routes = self._copy_routes(temp_routes)
                best_unassigned = list(temp_unassigned)
                best_unassigned_len = new_unassigned_len
                best_dist = new_dist
                    
            temp = max(0.1, temp * current_cooling_rate)
            
        self.in_feasibility_search = False
        return best_routes, best_unassigned
