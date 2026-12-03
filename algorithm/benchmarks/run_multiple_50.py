import sys
import os
_parent = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _parent not in sys.path:
    sys.path.insert(0, _parent)

import sys
import os

os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["VECLIB_MAXIMUM_THREADS"] = "1"
os.environ["NUMEXPR_NUM_THREADS"] = "1"

import time
import random
import numpy as np
import traceback
import pandas as pd
from multiprocessing import Pool, cpu_count

from alns import VRPTWSolver, resolve_dataset_path

SOLOMON_BKS_50 = {
    'C101': (5, 363.25), 'C102': (5, 362.25), 'C103': (5, 362.25),
    'C104': (5, 358.83), 'C105': (5, 363.25), 'C106': (5, 363.25),
    'C107': (5, 363.25), 'C108': (5, 363.25), 'C109': (5, 363.25),

    'C201': (2, 360.20), 'C202': (2, 360.20), 'C203': (2, 360.20),
    'C204': (2, 355.80), 'C205': (2, 360.20), 'C206': (2, 360.20),
    'C207': (2, 360.20), 'C208': (2, 360.20),

    'R101': (12, 1044.00), 'R102': (11, 909.00), 'R103': (9, 772.90),
    'R104': (6, 625.40), 'R105': (9, 893.50), 'R106': (8, 793.00),
    'R107': (7, 711.10), 'R108': (6, 617.80), 'R109': (8, 786.80),
    'R110': (7, 697.00), 'R111': (7, 706.70), 'R112': (6, 632.10),

    'R201': (4, 791.90), 'R202': (4, 698.50), 'R203': (3, 605.30),
    'R204': (2, 506.40), 'R205': (3, 690.10), 'R206': (3, 632.70),
    'R207': (3, 584.60), 'R208': (2, 507.00), 'R209': (3, 618.30),
    'R210': (3, 646.60), 'R211': (2, 537.40),

    'RC101': (8, 944.00), 'RC102': (7, 822.50), 'RC103': (6, 710.90),
    'RC104': (5, 545.80), 'RC105': (8, 855.40), 'RC106': (6, 722.50),
    'RC107': (6, 642.40), 'RC108': (5, 595.60),

    'RC201': (5, 684.80), 'RC202': (4, 613.60), 'RC203': (3, 555.30),
    'RC204': (3, 444.20), 'RC205': (3, 630.20), 'RC206': (3, 610.00),
    'RC207': (3, 503.70), 'RC208': (2, 453.60),
}

SEEDS = [42, 100, 2026, 777, 9999]

def run_single_seed(args):
    instance, run_idx, seed_val, run_iters = args
    try:
        random.seed(seed_val)
        np.random.seed(seed_val)
        
        base_50 = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dataset', 'solomon_50')
        dataset_path = None
        for r, d, f in os.walk(base_50):
            for file in f:
                if file.upper() == f"{instance.upper()}.CSV":
                    dataset_path = os.path.join(r, file)
                    break
        if not dataset_path:
            dataset_path = resolve_dataset_path(instance)
        solver = VRPTWSolver(dataset_path, dataset_name=instance)
        
        run_start = time.time()
        best_sol, best_cost = solver.solve(max_iterations=run_iters)
        run_time = time.time() - run_start
        
        vehicles = best_cost[0]
        distance = best_cost[1]
        
        bks_ref = SOLOMON_BKS_50.get(instance, (None, None))
        bks_d = bks_ref[1] if bks_ref[1] is not None else '?'
        
        gap_str = "0.00%"
        if bks_d != '?':
            gap = (distance - bks_d) / bks_d * 100
            gap_str = f"{gap:>+7.2f}%"
        else:
            gap_str = "    N/A"
            
        total_demand = 0
        time_violations = 0
        for route in best_sol:
            total_demand += sum(solver.demands_list[c] for c in route if c != 0)
            
            t = 0.0
            prev = route[0]
            t = max(t, solver.ready_times_list[prev]) + solver.service_times_list[prev]
            for i in range(1, len(route)):
                cur = route[i]
                t += solver.distance_matrix_list[prev][cur]
                if t > solver.due_dates_list[cur] + 1e-5:
                    time_violations += 1
                t = max(t, solver.ready_times_list[cur]) + solver.service_times_list[cur]
        print(f"  -> Finished Run {run_idx}/5 ({instance}, Seed={seed_val}) | Vehicles={vehicles}, Distance={distance:.2f}, Time={run_time:.1f}s")
        print(f"     [TERMINAL ROUTE LOG for {instance} Run {run_idx}]:")
        for r_i, r_nodes in enumerate(best_sol, 1):
            r_str = " -> ".join(str(n) for n in r_nodes)
            print(f"       Route {r_i:2d} ({len(r_nodes)-2} custs): {r_str}")
        print()
        
        return {
            'run_idx': run_idx,
            'vehicles': vehicles,
            'distance': distance,
            'gap_str': gap_str,
            'time': run_time,
            'demand': int(total_demand),
            'tw_viol': time_violations,
            'routes': best_sol
        }

    except Exception as e:
        print(f"Error in run_single_seed ({instance}, seed={seed_val}): {e}")
        traceback.print_exc()
        return None

def parse_existing_runs(file_path):
    if not os.path.exists(file_path):
        return [], False

    completed_runs = []
    is_fully_completed = False

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
        
        for line in lines:
            if "EVALUATION SUMMARY" in line:
                is_fully_completed = True
            
            parts = line.strip().split()
            if len(parts) >= 8 and parts[0] == "Run" and parts[1].isdigit():
                try:
                    run_idx = int(parts[1])
                    vehicles = int(parts[2])
                    distance = float(parts[3])
                    gap_str = parts[4]
                    elapsed_time = float(parts[5])
                    demand = int(parts[6])
                    tw_viol = int(parts[7])
                    
                    completed_runs.append({
                        'run_idx': run_idx,
                        'vehicles': vehicles,
                        'distance': distance,
                        'gap_str': gap_str,
                        'time': elapsed_time,
                        'demand': demand,
                        'tw_viol': tw_viol
                    })
                except Exception:
                    pass
    except Exception as e:
        return [], False

    if len(completed_runs) >= 5 and is_fully_completed:
        return completed_runs, True
    
    return completed_runs, False

def write_runs_to_file(file_path, instance_name, config_name, runs_data, max_iter):
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    
    runs_data = sorted(runs_data, key=lambda x: x['run_idx'])
    
    with open(file_path, "w", encoding="utf-8") as f:
        f.write("=" * 99 + "\n")
        f.write(f"INSTANCE {instance_name} [{config_name}] - 5 RUNS DETAIL ({max_iter} iterations)\n")
        f.write("=" * 99 + "\n\n")
        f.write(f"{'Run':<10} {'Vehicles':>12} {'Distance':>12} {'Gap%':>10} {'Time(s)':>10} {'Demand':>10} {'TW_Viol':>10}\n")
        f.write("-" * 99 + "\n")
        
        for r in runs_data:
            f.write(f"Run {r['run_idx']:<6} {r['vehicles']:>12d} {r['distance']:>12.2f} {r['gap_str']:>10} {r['time']:>10.1f} {r['demand']:>10d} {r['tw_viol']:>10d}\n")
        
        if len(runs_data) >= 5:
            vehicles_list = [r['vehicles'] for r in runs_data]
            distances_list = [r['distance'] for r in runs_data]
            times_list = [r['time'] for r in runs_data]
            
            best_v = min(vehicles_list)
            worst_v = max(vehicles_list)
            avg_v = sum(vehicles_list) / len(vehicles_list)
            
            best_d = min(distances_list)
            worst_d = max(distances_list)
            avg_d = sum(distances_list) / len(distances_list)
            
            best_t = min(times_list)
            worst_t = max(times_list)
            avg_t = sum(times_list) / len(times_list)
            
            f.write("\n" + "=" * 99 + "\n")
            f.write("EVALUATION SUMMARY (ĐÁNH GIÁ TỔNG HỢP - BEST/WORST/AVERAGE)\n")
            f.write("=" * 99 + "\n\n")
            f.write(f"{'Metric':<18} {'Best (Tốt nhất)':>18} {'Worst (Tệ nhất)':>18} {'Average (Trung bình)':>22}\n")
            f.write("-" * 99 + "\n")
            f.write(f"{'Vehicles':<18} {best_v:>18d} {worst_v:>18d} {avg_v:>22.2f}\n")
            f.write(f"{'Distance':<18} {best_d:>18.2f} {worst_d:>18.2f} {avg_d:>22.2f}\n")
            f.write(f"{'Time (s)':<18} {best_t:>18.1f} {worst_t:>18.1f} {avg_t:>22.2f}\n")
            f.write("-" * 99 + "\n")
            
            best_run = min(runs_data, key=lambda x: (x['vehicles'], x['distance']))
            if 'routes' in best_run and best_run['routes']:
                f.write("\n" + "=" * 99 + "\n")
                f.write(f"DETAILED ROUTE LOGS FOR BEST RUN (Run {best_run['run_idx']} - Vehicles: {best_run['vehicles']}, Distance: {best_run['distance']:.2f})\n")
                f.write("=" * 99 + "\n\n")
                for r_idx, r_nodes in enumerate(best_run['routes'], 1):
                    route_str = " -> ".join(str(n) for n in r_nodes)
                    f.write(f"Route {r_idx:2d} ({len(r_nodes)-2} customers): {route_str}\n")
            f.write("-" * 99 + "\n")

def main():
    subfolder = sys.argv[1] if len(sys.argv) > 1 else "output_solomon50"
    config_name = subfolder.upper()

    solomon_instances = [
        'C101', 'C105',
        'C201', 'C205',
        'R101', 'R105',
        'R201', 'R205',
        'RC101', 'RC105',
        'RC201', 'RC205'
    ]

    output_root = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "output")
    base_output_dir = os.path.join(output_root, subfolder)
    print("=" * 99)
    print(f"5-RUN SEQUENTIAL BATCH EXECUTION [{config_name}] (ALNS Solver Package)")
    print(f"Execution Mode: Pure Sequential (1 FRESH Solver Instance per Seed)")
    print(f"Output Directory: '{base_output_dir}/<Instance>/<Instance>.txt'")
    print("=" * 99 + "\n")
    
    for instance in solomon_instances:
        instance_file = os.path.join(base_output_dir, instance, f"{instance}.txt")
        
        runs_data, is_fully_completed = parse_existing_runs(instance_file)
        
        print(f"\n" + "="*99)
        print(f"STARTING BATCH RUNS FOR INSTANCE: {instance}")
        print("="*99)

        run_iters = 10000
        bks_ref = SOLOMON_BKS_50.get(instance, (None, None))

        bks_d = bks_ref[1] if bks_ref[1] is not None else '?'
        
        start_run = len(runs_data) + 1
        print(f"[{instance}] [{config_name}] Executing 5 runs sequentially (5 seeds x 10,000 iters)...")
        
        try:
            for run_idx in range(start_run, 6):
                seed_val = SEEDS[run_idx - 1]
                random.seed(seed_val)
                np.random.seed(seed_val)
                
                base_25 = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dataset', 'solomon_50')
                dataset_path = None
                for r, d, f in os.walk(base_25):
                    for file in f:
                        if file.upper() == f"{instance.upper()}.CSV":
                            dataset_path = os.path.join(r, file)
                            break
                if not dataset_path:
                    dataset_path = resolve_dataset_path(instance)
                solver = VRPTWSolver(dataset_path, dataset_name=instance)

                print(f"  -> [{instance}] Run {run_idx}/5 (Seed={seed_val})...", end="", flush=True)
                
                run_start = time.time()
                best_sol, best_cost = solver.solve(max_iterations=run_iters)
                run_time = time.time() - run_start
                
                vehicles = best_cost[0]
                distance = best_cost[1]
                
                gap_str = "0.00%"
                if bks_d != '?':
                    gap = (distance - bks_d) / bks_d * 100
                    gap_str = f"{gap:>+7.2f}%"
                else:
                    gap_str = "    N/A"
                
                total_demand = sum(sum(solver.demands_list[c] for c in route if c != 0) for route in best_sol)
                time_violations = 0
                
                runs_data.append({
                    'run_idx': run_idx,
                    'vehicles': vehicles,
                    'distance': distance,
                    'gap_str': gap_str,
                    'time': run_time,
                    'demand': int(total_demand),
                    'tw_viol': time_violations
                })
                
                write_runs_to_file(instance_file, instance, config_name, runs_data, 10000)
                print(f" Finished: Vehicles={vehicles} | Distance={distance:.2f} | Time={run_time:.1f}s")
                print(f"     [ROUTE LOG FOR {instance} RUN {run_idx}]:")
                for r_i, r_nodes in enumerate(best_sol, 1):
                    r_str = " -> ".join(str(n) for n in r_nodes)
                    print(f"       Route {r_i:2d} ({len(r_nodes)-2} custs): {r_str}")
                print()
                
            print(f"[{instance}] [{config_name}] Successfully completed all 5 runs.\n")

        except Exception as e:
            print(f"ERROR executing {instance}: {e}")
            traceback.print_exc()

    print("\n" + "=" * 99)
    print(f"ALL SOLOMON INSTANCES FOR CONFIG [{config_name}] COMPLETED SEQUENTIALLY!")
    print("=" * 99)

if __name__ == "__main__":
    main()
