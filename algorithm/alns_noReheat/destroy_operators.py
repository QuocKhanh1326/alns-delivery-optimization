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

class DestroyOperatorsMixin:
    def _targeted_neighborhood_destroy(self, routes, target_route_idx):
        routes_copy = self._copy_routes(routes)
        target_customers = [c for c in routes_copy[target_route_idx] if c != 0]
        if not target_customers:
            return routes_copy, []
        
        target_centroid = self._calculate_route_centroid(routes_copy[target_route_idx])
        
        route_distances = []
        for i, r in enumerate(routes_copy):
            if i == target_route_idx or len(r) <= 2:
                continue
            centroid = self._calculate_route_centroid(r)
            dx = target_centroid[0] - centroid[0]
            dy = target_centroid[1] - centroid[1]
            dist = math.sqrt(dx*dx + dy*dy)
            route_distances.append((dist, i))
        route_distances.sort()
        
        request_bank = list(target_customers)
        for c in target_customers:
            routes_copy[target_route_idx].remove(c)
        
        num_nearby_routes = min(4, len(route_distances))
        for _, ri in route_distances[:num_nearby_routes]:
            route = routes_copy[ri]
            cust_dists = []
            for ci in range(1, len(route) - 1):
                c = route[ci]
                min_dist = min(self.distance_matrix[c][tc] for tc in target_customers)
                cust_dists.append((min_dist, c))
            cust_dists.sort()
            num_remove = min(3, len(cust_dists))
            for _, c in cust_dists[:num_remove]:
                if c in route:
                    route.remove(c)
                    request_bank.append(c)
        
        routes_copy = [r for r in routes_copy if len(r) > 2]
        return routes_copy, request_bank

    def temporal_bottleneck_removal(self, routes, k=15):
        routes_copy = self._copy_routes(routes)
        request_bank = []
        
        all_served = [c for r in routes_copy for c in r if c != 0]
        if not all_served:
            return routes_copy, []
            
        widths = []
        for c in all_served:
            width = self.due_dates_list[c] - self.ready_times_list[c]
            widths.append((width, c))
            
        widths.sort()
        
        seed_pool = widths[:min(5, len(widths))]
        seed_c = random.choice(seed_pool)[1]
        
        for r in routes_copy:
            if seed_c in r:
                r.remove(seed_c)
                request_bank.append(seed_c)
                break
                
        dists = []
        for c in all_served:
            if c != seed_c:
                dist = self.distance_matrix_list[seed_c][c]
                dists.append((dist, c))
        dists.sort()
        
        to_remove_count = min(k - 1, len(dists))
        for i in range(to_remove_count):
            c_remove = dists[i][1]
            for r in routes_copy:
                if c_remove in r:
                    r.remove(c_remove)
                    request_bank.append(c_remove)
                    break
                    
        routes_copy = [r for r in routes_copy if len(r) > 2]
        return routes_copy, request_bank

    def slack_based_removal(self, routes, unassigned, k=15):
        routes_copy = self._copy_routes(routes)
        request_bank = []
        if not unassigned:
            return self.random_removal(routes, k)
        seed_c = random.choice(unassigned)
        best_violation = float('inf')
        best_pos = None
        dm = self.distance_matrix_list
        demands = self.demands_list
        ready = self.ready_times_list
        due = self.due_dates_list
        service = self.service_times_list
        for ri, route in enumerate(routes_copy):
            if len(route) <= 2:
                violation = 0
                if violation < best_violation:
                    best_violation = violation
                    best_pos = (ri, 1)
                continue
            route_demand = sum(demands[node] for node in route)
            for pi in range(1, len(route)):
                cap_violation = max(0, route_demand + demands[seed_c] - self.vehicle_capacity)
                test_route = route[:pi] + [seed_c] + route[pi:]
                tw_violation = 0
                curr_time = 0
                for node_idx, node in enumerate(test_route):
                    if node_idx == 0:
                        curr_time = max(ready[node], curr_time)
                    else:
                        prev_node = test_route[node_idx - 1]
                        travel_time = dm[prev_node][node]
                        curr_time = curr_time + service[prev_node] + travel_time
                        if curr_time > due[node]:
                            tw_violation += (curr_time - due[node])
                        curr_time = max(ready[node], curr_time)
                violation = cap_violation * 10.0 + tw_violation
                if violation < best_violation:
                    best_violation = violation
                    best_pos = (ri, pi)
        if best_pos:
            ri, pi = best_pos
            route = routes_copy[ri]
            if len(route) > 2:
                to_remove_indices = []
                if pi > 1:
                    to_remove_indices.append(pi - 1)
                if pi < len(route) - 1:
                    to_remove_indices.append(pi)
                to_remove_custs = [route[idx] for idx in to_remove_indices if route[idx] != 0]
                for cust in to_remove_custs:
                    if cust in route:
                        route.remove(cust)
                        request_bank.append(cust)
                all_served = [c for r in routes_copy for c in r if c != 0]
                if len(request_bank) < k and all_served:
                    dists = [(dm[seed_c][c], c) for c in all_served if c not in request_bank]
                    dists.sort()
                    for _, c in dists[:k - len(request_bank)]:
                        for r in routes_copy:
                            if c in r:
                                r.remove(c)
                                request_bank.append(c)
                                break
        routes_copy = [r for r in routes_copy if len(r) > 2]
        return routes_copy, request_bank

    def _update_historical_memory(self, solution, cost):
        self.elite_solutions.append((cost, self._copy_routes(solution)))
        self.elite_solutions.sort(key=lambda x: x[0])
        if len(self.elite_solutions) > self.elite_size:
            self.elite_solutions.pop()
        
        dm = self.distance_matrix_list
        for r in solution:
            for i in range(len(r) - 1):
                u, v = r[i], r[i+1]
                dist = dm[u][v]
                if dist < self.h_edge[u][v]:
                    self.h_edge[u][v] = dist
                    
        self.h_req.fill(0.0)
        pool_size = len(self.elite_solutions)
        if pool_size > 0:
            for _, sol in self.elite_solutions:
                for r in sol:
                    custs = [c for c in r if c != 0]
                    for i in range(len(custs)):
                        for j in range(i + 1, len(custs)):
                            c1, c2 = custs[i], custs[j]
                            self.h_req[c1][c2] += 1.0
                            self.h_req[c2][c1] += 1.0
            self.h_req /= pool_size

    def history_node_pair_removal(self, routes, k=15):
        routes_copy = self._copy_routes(routes)
        request_bank = []
        dm = self.distance_matrix_list
        
        edge_penalties = {}
        for r in routes_copy:
            for i in range(1, len(r) - 1):
                c = r[i]
                prev_node, next_node = r[i-1], r[i+1]
                curr_cost = dm[prev_node][c] + dm[c][next_node]
                best_hist_cost = self.h_edge[prev_node][c] + self.h_edge[c][next_node]
                if best_hist_cost == float('inf'):
                    best_hist_cost = curr_cost
                edge_penalties[c] = max(0.0, curr_cost - best_hist_cost)
                
        sorted_custs = sorted(edge_penalties.items(), key=lambda x: x[1], reverse=True)
        k = min(k, len(sorted_custs))
        p = 6
        for _ in range(k):
            if not sorted_custs:
                break
            y = random.random()
            idx = min(int(y ** p * len(sorted_custs)), len(sorted_custs) - 1)
            chosen = sorted_custs.pop(idx)[0]
            for r in routes_copy:
                if chosen in r:
                    r.remove(chosen)
                    request_bank.append(chosen)
                    break
                    
        routes_copy = [r for r in routes_copy if len(r) > 2]
        return routes_copy, request_bank

    def history_request_pair_removal(self, routes, k=15):
        routes_copy = self._copy_routes(routes)
        request_bank = []
        all_customers = [c for r in routes_copy for c in r if c != 0]
        if not all_customers:
            return routes_copy, request_bank
        
        seed = random.choice(all_customers)
        request_bank.append(seed)
        for r in routes_copy:
            if seed in r:
                r.remove(seed)
                break
                
        remaining = [c for c in all_customers if c != seed]
        k = min(k - 1, len(remaining))
        
        remaining.sort(key=lambda c: self.h_req[seed][c])
        p = 6
        for _ in range(k):
            if not remaining:
                break
            y = random.random()
            idx = min(int(y ** p * len(remaining)), len(remaining) - 1)
            chosen = remaining.pop(idx)
            for r in routes_copy:
                if chosen in r:
                    r.remove(chosen)
                    request_bank.append(chosen)
                    break
                    
        routes_copy = [r for r in routes_copy if len(r) > 2]
        return routes_copy, request_bank

    def random_removal(self, routes, k=15):
        routes_copy = self._copy_routes(routes)
        request_bank = []
        
        all_customers = [c for route in routes_copy for c in route if c != 0]
        k = min(k, len(all_customers))
        to_remove = random.sample(all_customers, k)
        
        for customer in to_remove:
            for route in routes_copy:
                if customer in route:
                    route.remove(customer)
                    request_bank.append(customer)
                    break
        
        routes_copy = [r for r in routes_copy if len(r) > 2]
        return routes_copy, request_bank

    def shaw_removal(self, routes, k=15):
        routes_copy = self._copy_routes(routes)
        request_bank = []
        
        all_customers = [c for route in routes_copy for c in route if c != 0]
        if not all_customers:
            return routes_copy, request_bank
        
        seed = random.choice(all_customers)
        request_bank.append(seed)
        
        for route in routes_copy:
            if seed in route:
                route.remove(seed)
                break
        
        k = min(k - 1, len(all_customers) - 1)
        remaining_customers = [c for c in all_customers if c != seed]
        
        min_relatedness = {c: float('inf') for c in remaining_customers}
        last_added = seed
        p = 6
        
        dm = self.distance_matrix_list
        rt = self.ready_times_list
        demands = self.demands_list
        
        for _ in range(k):
            if not remaining_customers:
                break
            
            for c in remaining_customers:
                dist = dm[last_added][c]
                time_diff = abs(rt[last_added] - rt[c])
                demand_diff = abs(demands[last_added] - demands[c])
                
                time_weight = 1.0
                rel = dist + time_weight * time_diff + 0.1 * demand_diff
                
                if rel < min_relatedness[c]:
                    min_relatedness[c] = rel
            
            relatedness = [(c, min_relatedness[c]) for c in remaining_customers]
            relatedness.sort(key=lambda x: x[1])
            
            y = random.random()
            idx = int(y ** p * len(relatedness))
            idx = min(idx, len(relatedness) - 1)
            chosen = relatedness[idx][0]
            
            for route in routes_copy:
                if chosen in route:
                    route.remove(chosen)
                    request_bank.append(chosen)
                    remaining_customers.remove(chosen)
                    del min_relatedness[chosen]
                    last_added = chosen
                    break
        
        routes_copy = [r for r in routes_copy if len(r) > 2]
        return routes_copy, request_bank

    def worst_removal(self, routes, k=15):
        routes_copy = self._copy_routes(routes)
        request_bank = []
        
        contributions = {}
        dm = self.distance_matrix_list
        for route in routes_copy:
            for i in range(1, len(route) - 1):
                customer = route[i]
                prev_node, next_node = route[i-1], route[i+1]
                cost_with = dm[prev_node][customer] + dm[customer][next_node]
                cost_without = dm[prev_node][next_node]
                contributions[customer] = cost_with - cost_without
        
        sorted_customers = sorted(contributions.items(), key=lambda x: x[1], reverse=True)
        k = min(k, len(sorted_customers))
        for _ in range(k):
            idx = int(random.random()**3 * len(sorted_customers))
            customer = sorted_customers.pop(idx)[0]
            for route in routes_copy:
                if customer in route:
                    route.remove(customer)
                    request_bank.append(customer)
                    break
        
        routes_copy = [r for r in routes_copy if len(r) > 2]
        return routes_copy, request_bank

    def cluster_removal(self, routes, k=15):
        routes_copy = self._copy_routes(routes)
        request_bank = []
        
        all_customers = [c for route in routes_copy for c in route if c != 0]
        if not all_customers:
            return routes_copy, request_bank
        
        seed = random.choice(all_customers)
        request_bank.append(seed)
        
        for route in routes_copy:
            if seed in route:
                route.remove(seed)
                break
        
        dm = self.distance_matrix_list
        distances_from_seed = [(c, dm[seed][c]) for c in all_customers if c != seed]
        distances_from_seed.sort(key=lambda x: x[1])
        
        k = min(k - 1, len(distances_from_seed))
        for _ in range(k):
            idx = int(random.random()**3 * len(distances_from_seed))
            customer = distances_from_seed.pop(idx)[0]
            for route in routes_copy:
                if customer in route:
                    route.remove(customer)
                    request_bank.append(customer)
                    break
        
        routes_copy = [r for r in routes_copy if len(r) > 2]
        return routes_copy, request_bank

    def route_removal(self, routes, num_routes=1):
        routes_copy = self._copy_routes(routes)
        request_bank = []
        
        if len(routes_copy) <= 1:
            return routes_copy, request_bank
        
        isolation_scores = []
        for i, route_i in enumerate(routes_copy):
            if len(route_i) <= 2:
                isolation_scores.append((float('-inf'), i))
                continue
            
            centroid_i = self._calculate_route_centroid(route_i)
            
            min_dist_to_others = float('inf')
            for j, route_j in enumerate(routes_copy):
                if i != j and len(route_j) > 2:
                    centroid_j = self._calculate_route_centroid(route_j)
                    dx = centroid_i[0] - centroid_j[0]
                    dy = centroid_i[1] - centroid_j[1]
                    dist = math.sqrt(dx*dx + dy*dy)
                    min_dist_to_others = min(min_dist_to_others, dist)
            
            isolation_scores.append((min_dist_to_others, i))
        
        isolation_scores.sort(reverse=True)
        
        num_routes = min(num_routes, len(routes_copy) - 1)
        routes_to_remove = [idx for score, idx in isolation_scores[:num_routes]]
        
        for idx in sorted(routes_to_remove, reverse=True):
            route = routes_copy[idx]
            request_bank.extend([c for c in route if c != 0])
            routes_copy.pop(idx)
        
        return routes_copy, request_bank

    def history_removal(self, routes, k=15):
        routes_copy = self._copy_routes(routes)
        request_bank = []
        
        all_customers = [c for route in routes_copy for c in route if c != 0]
        if not all_customers or not self.elite_solutions:
            return self.random_removal(routes, k)
        
        current_route_map = {}
        for ri, route in enumerate(routes_copy):
            for c in route:
                if c != 0:
                    current_route_map[c] = ri
        
        elite_best = min(self.elite_solutions, key=lambda x: x[0])
        elite_route_map = {}
        for ri, route in enumerate(elite_best[1]):
            for c in route:
                if c != 0:
                    elite_route_map[c] = ri
        
        scores = []
        for c in all_customers:
            if c in elite_route_map and current_route_map.get(c) != elite_route_map.get(c):
                scores.append((c, 1.0 + random.random() * 0.5))
            else:
                scores.append((c, random.random() * 0.3))
        
        scores.sort(key=lambda x: x[1], reverse=True)
        k = min(k, len(scores))
        
        for i in range(k):
            customer = scores[i][0]
            for route in routes_copy:
                if customer in route:
                    route.remove(customer)
                    request_bank.append(customer)
                    break
        
        routes_copy = [r for r in routes_copy if len(r) > 2]
        return routes_copy, request_bank

    def intertwined_removal(self, routes, k=15):
        if len(routes) <= 1:
            return self.random_removal(routes, k)
            
        valid_route_indices = [i for i, r in enumerate(routes) if len(r) > 3]
        if not valid_route_indices:
            return self.random_removal(routes, k)
            
        seed_idx = random.choice(valid_route_indices)
        seed_route = routes[seed_idx]
        seed_custs = [c for c in seed_route if c != 0]
        
        dm = self.distance_matrix_list
        best_overlap_score = -1.0
        target_idx = -1
        
        for ri, route in enumerate(routes):
            if ri == seed_idx or len(route) <= 3:
                continue
            score = 0.0
            for c_seed in seed_custs:
                for c_other in route:
                    if c_other != 0:
                        score += 1.0 / (dm[c_seed][c_other] + 0.1)
            if score > best_overlap_score:
                best_overlap_score = score
                target_idx = ri
                
        if target_idx == -1:
            return self.random_removal(routes, k)
            
        target_route = routes[target_idx]
        target_custs = [c for c in target_route if c != 0]
        candidate_custs = list(set(seed_custs + target_custs))
        
        node_scores = []
        for c in candidate_custs:
            other_route_custs = target_custs if c in seed_custs else seed_custs
            c_score = sum(1.0 / (dm[c][oc] + 0.1) for oc in other_route_custs)
            node_scores.append((c_score, c))
            
        node_scores.sort(reverse=True)
        
        removed_custs = []
        while len(removed_custs) < k and node_scores:
            D = 4
            idx = int(len(node_scores) * (random.random() ** D))
            _, chosen = node_scores.pop(idx)
            removed_custs.append(chosen)
            
        routes_copy = self._copy_routes(routes)
        request_bank = []
        for c in removed_custs:
            for route in routes_copy:
                if c in route:
                    route.remove(c)
                    request_bank.append(c)
                    break
                    
        routes_copy = [r for r in routes_copy if len(r) > 2]
        return routes_copy, request_bank
