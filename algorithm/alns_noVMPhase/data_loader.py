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

class DataLoaderMixin:
    def _calculate_distance_matrix(self):
        cache_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), 'distance_matrix'))
        os.makedirs(cache_dir, exist_ok=True)
        cache_file = os.path.join(cache_dir, f"{self.dataset_name}_dist_matrix.npy")
        
        if os.path.exists(cache_file):
            distance_matrix = np.load(cache_file)
        else:
            coords = self.coordinates.astype(np.float64)
            diff = coords[:, np.newaxis, :] - coords[np.newaxis, :, :]
            distance_matrix = np.sqrt(np.sum(diff ** 2, axis=2))
            np.save(cache_file, distance_matrix)
            
        self.max_noise = np.mean(distance_matrix[distance_matrix > 0]) * 0.4
        return distance_matrix
    
    @staticmethod
    def _copy_routes(routes):
        return [list(r) for r in routes]

    def _calculate_route_cost(self, route):
        if len(route) <= 1:
            return 0.0
        return float(np.sum(self.distance_matrix[route[:-1], route[1:]]))

    def _calculate_routes_cost(self, routes):
        total_distance = sum(self._calculate_route_cost(route) for route in routes)
        
        routed_custs = set()
        for r in routes:
            for node in r:
                if node != 0:
                    routed_custs.add(node)
        unrouted_count = (self.customers - 1) - len(routed_custs)
        
        penalty = unrouted_count * 1e8
        return (len(routes), total_distance + penalty)

    def _format_distance(self, dist_val):
        if dist_val >= 1e8:
            clean_dist = dist_val % 1e8
        else:
            clean_dist = dist_val
            
        if self.dataset_name == 'REALTIME':
            return f"{clean_dist:.2f}"
        return f"{clean_dist:.2f}"

    def _calculate_route_demand(self, route):
        return float(np.sum(self.demands[route]))

    def _is_route_feasible(self, route):
        demands = self.demands_list
        cap = self.vehicle_capacity
        dm = self.distance_matrix_list
        rt = self.ready_times_list
        dd = self.due_dates_list
        st = self.service_times_list
        
        load = 0.0
        for c in route:
            if c != 0:
                load += demands[c]
        if load > cap:
            return False
        
        t = 0.0
        prev = route[0]
        t = max(t, rt[prev]) + st[prev]
        for i in range(1, len(route)):
            cur = route[i]
            t += dm[prev][cur]
            if t > dd[cur] + 1e-5:
                return False
            t = max(t, rt[cur]) + st[cur]
            prev = cur
        
        return True

    def _is_route_tw_feasible(self, route):
        dm = self.distance_matrix_list
        rt = self.ready_times_list
        dd = self.due_dates_list
        st = self.service_times_list
        
        t = 0.0
        prev = route[0]
        t = max(t, rt[prev]) + st[prev]
        for i in range(1, len(route)):
            cur = route[i]
            t += dm[prev][cur]
            if t > dd[cur] + 1e-5:
                return False
            t = max(t, rt[cur]) + st[cur]
            prev = cur
        return True

    def _precompute_route_times(self, route):
        dm = self.distance_matrix_list
        rt = self.ready_times_list
        st = self.service_times_list
        n = len(route)
        cum = [0.0] * n
        t = max(0.0, rt[route[0]]) + st[route[0]]
        cum[0] = t
        for i in range(1, n):
            node = route[i]
            t += dm[route[i-1]][node]
            t = max(t, rt[node])
            t += st[node]
            cum[i] = t
        return cum

    def _can_insert_fast(self, route, pos, customer, cum_times):
        dm = self.distance_matrix_list
        rt = self.ready_times_list
        dd = self.due_dates_list
        st = self.service_times_list
        
        prev_node = route[pos - 1]
        prev_depart = cum_times[pos - 1]
        arrival_cust = prev_depart + dm[prev_node][customer]
        if arrival_cust > dd[customer] + 1e-5:
            return False
        depart_cust = max(arrival_cust, rt[customer]) + st[customer]
        
        prev_depart_new = depart_cust
        prev_node_new = customer
        for i in range(pos, len(route)):
            node = route[i]
            arrival = prev_depart_new + dm[prev_node_new][node]
            if arrival > dd[node] + 1e-5:
                return False
            new_depart = max(arrival, rt[node]) + st[node]
            if new_depart <= cum_times[i] + 1e-9:
                return True
            prev_depart_new = new_depart
            prev_node_new = node
        return True

    def savings_insertion(self):
        routes = [[0, i, 0] for i in range(1, self.customers)]
        savings = []
        dm = self.distance_matrix
        for i in range(1, self.customers):
            for j in range(1, self.customers):
                if i != j:
                    s = dm[0][i] + dm[0][j] - dm[i][j]
                    savings.append((s, i, j))
        
        savings.sort(key=lambda x: x[0], reverse=True)
        
        for s, i, j in savings:
            r_i, r_j = None, None
            idx_i, idx_j = -1, -1
            
            for idx, r in enumerate(routes):
                if r[1] == i and len(r) == 3:
                    r_i = r
                    idx_i = idx
                elif r[-2] == i:
                    r_i = r
                    idx_i = idx
                    
                if r[1] == j:
                    r_j = r
                    idx_j = idx
                elif r[-2] == j and len(r) == 3:
                    r_j = r
                    idx_j = idx
            
            if r_i is not None and r_j is not None and idx_i != idx_j:
                if r_i[-2] == i and r_j[1] == j:
                    merged = r_i[:-1] + r_j[1:]
                    if self._is_route_feasible(merged):
                        routes[idx_i] = merged
                        routes.pop(idx_j)
                        
        if not routes or any(len(r) <= 2 for r in routes):
            return self._greedy_nearest_neighbor()
            
        return routes

    def _randomized_nearest_neighbor(self):
        routes = []
        unrouted = set(range(1, self.customers))
        
        while unrouted:
            route = [0]
            current_load = 0
            current_time = 0
            current_node = 0
            
            while unrouted:
                candidates = []
                for customer in unrouted:
                    if current_load + self.demands[customer] <= self.vehicle_capacity:
                        arrival_time = current_time + self.distance_matrix[current_node][customer]
                        if arrival_time <= self.due_dates[customer]:
                            service_end = max(arrival_time, self.ready_times[customer]) + self.service_times[customer]
                            if service_end + self.distance_matrix[customer][0] <= self.due_dates[0]:
                                dist = self.distance_matrix[current_node][customer]
                                candidates.append((dist, customer))
                
                if not candidates:
                    break
                
                candidates.sort()
                top_k = min(3, len(candidates))
                best_customer = random.choice(candidates[:top_k])[1]
                
                route.append(best_customer)
                current_load += self.demands[best_customer]
                current_time = max(current_time + self.distance_matrix[current_node][best_customer],
                                 self.ready_times[best_customer]) + self.service_times[best_customer]
                current_node = best_customer
                unrouted.remove(best_customer)
            
            if len(route) == 1:
                break
            route.append(0)
            routes.append(route)
        
        return routes

    def _greedy_nearest_neighbor(self):
        routes = []
        unrouted = set(range(1, self.customers))
        
        while unrouted:
            route = [0]
            current_load = 0
            current_time = 0
            current_node = 0
            
            while unrouted:
                best_customer = None
                best_distance = float('inf')
                
                for customer in unrouted:
                    if current_load + self.demands[customer] <= self.vehicle_capacity:
                        arrival_time = current_time + self.distance_matrix[current_node][customer]
                        if arrival_time <= self.due_dates[customer]:
                            service_end = max(arrival_time, self.ready_times[customer]) + self.service_times[customer]
                            if service_end + self.distance_matrix[customer][0] <= self.due_dates[0]:
                                if self.distance_matrix[current_node][customer] < best_distance:
                                    best_distance = self.distance_matrix[current_node][customer]
                                    best_customer = customer
                
                if best_customer is None:
                    break
                
                route.append(best_customer)
                current_load += self.demands[best_customer]
                current_time = max(current_time + self.distance_matrix[current_node][best_customer],
                                 self.ready_times[best_customer]) + self.service_times[best_customer]
                current_node = best_customer
                unrouted.remove(best_customer)
            
            if len(route) == 1:
                break
            route.append(0)
            routes.append(route)
        
        return routes
