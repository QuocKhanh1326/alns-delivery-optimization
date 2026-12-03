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

class RepairOperatorsMixin:
    def greedy_insert_enhanced(self, routes, request_bank, noise=0.0, allow_new_route=True):
        routes_copy = self._copy_routes(routes)
        remaining = list(request_bank)
        demands = self.demands
        
        route_cum_times = [self._precompute_route_times(r) for r in routes_copy]
        route_demands = [self._calculate_route_demand(r) for r in routes_copy]
        
        best_insertions = {}
        for c in remaining:
            best_insertions[c] = {}
            for ri in range(len(routes_copy)):
                best_insertions[c][ri] = self._find_best_insertion_for_route(
                    c, ri, routes_copy[ri], route_cum_times[ri], route_demands[ri], noise, skip_empty=allow_new_route)
        
        while remaining:
            best_customer = None
            best_route_idx = None
            best_position = None
            best_cost = float('inf')
            
            for c in remaining:
                for ri, cached_val in best_insertions[c].items():
                    cost, pos = cached_val
                    if cost < best_cost:
                        best_cost = cost
                        best_customer = c
                        best_route_idx = ri
                        best_position = pos
            
            if best_customer is None:
                if allow_new_route and remaining:
                    customer = remaining[0]
                    new_route = [0, customer, 0]
                    if self._is_route_feasible(new_route):
                        routes_copy.append(new_route)
                        new_idx = len(routes_copy) - 1
                        route_cum_times.append(self._precompute_route_times(new_route))
                        route_demands.append(self._calculate_route_demand(new_route))
                        remaining.remove(customer)
                        del best_insertions[customer]
                        
                        for c in remaining:
                            best_insertions[c][new_idx] = self._find_best_insertion_for_route(
                                c, new_idx, new_route, route_cum_times[new_idx], route_demands[new_idx], noise, skip_empty=allow_new_route)
                    else:
                        remaining.remove(customer)
                        del best_insertions[customer]
                else:
                    break
            else:
                routes_copy[best_route_idx].insert(best_position, best_customer)
                route_cum_times[best_route_idx] = self._precompute_route_times(routes_copy[best_route_idx])
                route_demands[best_route_idx] += demands[best_customer]
                remaining.remove(best_customer)
                del best_insertions[best_customer]
                
                for c in remaining:
                    best_insertions[c][best_route_idx] = self._find_best_insertion_for_route(
                        c, best_route_idx, routes_copy[best_route_idx], route_cum_times[best_route_idx], route_demands[best_route_idx], noise, skip_empty=allow_new_route)
        
        return routes_copy, remaining

    def regret_k_enhanced(self, routes, request_bank, k=2, allow_infeasible=False, noise=0.0, allow_new_route=True):
        routes_copy = self._copy_routes(routes)
        remaining = list(request_bank)
        demands = self.demands
        
        route_cum_times = [self._precompute_route_times(r) for r in routes_copy]
        route_demands = [self._calculate_route_demand(r) for r in routes_copy]
        uninsertable = []
        
        best_insertions = {}
        for c in remaining:
            best_insertions[c] = {}
            for ri in range(len(routes_copy)):
                best_insertions[c][ri] = self._find_best_insertion_for_route(
                    c, ri, routes_copy[ri], route_cum_times[ri], route_demands[ri], noise, skip_empty=False)
        
        while remaining:
            customer_regrets = {}
            
            for customer in remaining:
                costs = []
                for ri, cached_val in best_insertions[customer].items():
                    cost, pos = cached_val
                    if cost < float('inf'):
                        costs.append((cost, ri, pos))
                
                if len(costs) < 2:
                    customer_regrets[customer] = (float('inf'), costs[0][1] if costs else None, costs[0][2] if costs else None)
                else:
                    costs.sort()
                    if k == 2:
                        regret = costs[1][0] - costs[0][0]
                    elif k == 3 and len(costs) >= 3:
                        regret = (costs[1][0] - costs[0][0]) + (costs[2][0] - costs[0][0])
                    elif k >= 3:
                        regret = sum(costs[i][0] - costs[0][0] for i in range(1, min(k, len(costs))))
                    else:
                        regret = costs[1][0] - costs[0][0]
                    customer_regrets[customer] = (regret, costs[0][1], costs[0][2])
            
            if not customer_regrets:
                break
            
            best_customer = max(customer_regrets.items(), key=lambda x: x[1][0])[0]
            regret, route_idx, position = customer_regrets[best_customer]
            
            if route_idx is not None:
                routes_copy[route_idx].insert(position, best_customer)
                route_cum_times[route_idx] = self._precompute_route_times(routes_copy[route_idx])
                route_demands[route_idx] += demands[best_customer]
                remaining.remove(best_customer)
                del best_insertions[best_customer]
                
                for c in remaining:
                    best_insertions[c][route_idx] = self._find_best_insertion_for_route(
                        c, route_idx, routes_copy[route_idx], route_cum_times[route_idx], route_demands[route_idx], noise, skip_empty=False)
            else:
                if allow_new_route:
                    new_route = [0, best_customer, 0]
                    if self._is_route_feasible(new_route):
                        routes_copy.append(new_route)
                        new_idx = len(routes_copy) - 1
                        route_cum_times.append(self._precompute_route_times(new_route))
                        route_demands.append(self._calculate_route_demand(new_route))
                        remaining.remove(best_customer)
                        del best_insertions[best_customer]
                        
                        for c in remaining:
                            best_insertions[c][new_idx] = self._find_best_insertion_for_route(
                                c, new_idx, new_route, route_cum_times[new_idx], route_demands[new_idx], noise, skip_empty=False)
                    else:
                        remaining.remove(best_customer)
                        del best_insertions[best_customer]
                        uninsertable.append(best_customer)
                else:
                    remaining.remove(best_customer)
                    del best_insertions[best_customer]
                    uninsertable.append(best_customer)
        
        return routes_copy, remaining + uninsertable

    def regret_k_insert_only(self, routes, request_bank, noise=0.0):
        return self.regret_k_enhanced(routes, request_bank, k=2, noise=noise)

    def roulette_wheel_select(self, operator_list):
        weights = [max(0.05, self.operator_weights.get(op, 1.0)) for op in operator_list]
        total = sum(weights)
        r = random.uniform(0, total)
        cumulative = 0
        for op, w in zip(operator_list, weights):
            cumulative += w
            if r <= cumulative:
                return op
        return operator_list[-1]

    def _update_weights(self):
        floored_count = 0
        for op in self.operator_weights:
            if self.segment_calls[op] > 0:
                score = self.segment_scores[op] / self.segment_calls[op]
                self.operator_weights[op] = (
                    self.operator_weights[op] * (1 - self.reaction_factor) +
                    self.reaction_factor * score
                )
                self.operator_weights[op] = max(0.05, self.operator_weights[op])
            if self.operator_weights[op] <= 0.051:
                floored_count += 1
            self.segment_scores[op] = 0.0
            self.segment_calls[op] = 0
            
        if floored_count >= 5:
            for op in self.operator_weights:
                self.operator_weights[op] = 1.0
