"""Main Integration Pipeline for ITS_Group3 Highway AID Project.

Author: Thanh vien 5 (Integration & Visualization Lead)
Role:
    - Integrates Member 1's SUMO network/demand/detectors, Member 2's TraCI connector &
      IncidentInjector, Member 3's CaliforniaAlgorithm (output/member3/california_algo.py),
      and Member 5's real-time Visualizer.
    - Evaluates all 18 station-lane pairs (S1..S7 x L0..L2) every 30s interval, matching
      the experimental setup evaluated by Member 4.
    - Triggers GUI RED vehicle highlighting, formatted ANSI Console alerts on alarm onset,
      and structured CSV logs (simulation_results.csv, visualizer_alerts.csv).

Usage:
    python main.py --scenario k1
    python main.py --scenario k2 --gui
    python main.py --scenario all
"""
from __future__ import annotations

import argparse
import csv
import sys
from dataclasses import replace
from pathlib import Path
from typing import Any, Optional

# Ensure project root and Member 3's module directory are in Python path
PROJECT_DIR = Path(__file__).resolve().parent
MEMBER3_DIR = PROJECT_DIR / "output" / "member3"
for path_entry in (str(PROJECT_DIR), str(MEMBER3_DIR)):
    if path_entry not in sys.path:
        sys.path.insert(0, path_entry)

# Import Member 2 modules
from incident_injector import IncidentInjector
from sumo_connector import SCENARIOS, load_traci, prepare_scenario_files, resolve_sumo_binary

# Import Member 3's CaliforniaAlgorithm (with safe fallback if directory is relocated)
try:
    from california_algo import CaliforniaAlgorithm  # type: ignore
    ALGO_SOURCE = "output/member3/california_algo.py"
except ImportError:
    ALGO_SOURCE = "built-in fallback"

    class CaliforniaAlgorithm:  # type: ignore
        """Fallback matching Member 3's CaliforniaAlgorithm interface."""

        def __init__(self, t1: float = 3.0, t2: float = 0.2, t3: float = 9.0, persistence_limit: int = 2) -> None:
            self.t1 = t1
            self.t2 = t2
            self.t3 = t3
            self.persistence_limit = persistence_limit
            self.counter_p: dict[str, int] = {}

        def evaluate_incident(self, pair_key: str, occ_up: float, occ_down: float) -> bool:
            if pair_key not in self.counter_p:
                self.counter_p[pair_key] = 0
            if occ_up <= 0:
                self.counter_p[pair_key] = max(0, self.counter_p[pair_key] - 1)
                return False
            occdf = occ_up - occ_down
            occrdf = occdf / occ_up
            is_matched = (occdf > self.t1) and (occrdf > self.t2) and (occ_down < self.t3)
            if is_matched:
                self.counter_p[pair_key] += 1
            else:
                self.counter_p[pair_key] = max(0, self.counter_p[pair_key] - 1)
            return self.counter_p[pair_key] >= self.persistence_limit


# Import Member 5 module
from visualizer import Style, Visualizer

STATION_POSITIONS = {
    "S1": 500.0,
    "S2": 1000.0,
    "S3": 1500.0,
    "S4": 2000.0,
    "S5": 2500.0,
    "S6": 3000.0,
    "S7": 3500.0,
}
STATION_KEYS = ["S1", "S2", "S3", "S4", "S5", "S6", "S7"]
LANES = [0, 1, 2]
BASE_SEED = 42


def find_stopped_vehicle_in_segment(
    traci: Any,
    lane_idx: int,
    pos_start: float,
    pos_end: float,
    injected_veh_id: Optional[str] = None,
) -> Optional[str]:
    """Identify a stopped vehicle inside the alerted segment for GUI highlighting."""
    target_lane_id = f"E_main_{lane_idx}"
    try:
        if injected_veh_id and injected_veh_id in traci.vehicle.getIDList():
            if traci.vehicle.getLaneID(injected_veh_id) == target_lane_id:
                veh_pos = float(traci.vehicle.getLanePosition(injected_veh_id))
                if pos_start <= veh_pos <= pos_end:
                    return injected_veh_id

        for veh_id in traci.lane.getLastStepVehicleIDs(target_lane_id):
            veh_pos = float(traci.vehicle.getLanePosition(veh_id))
            speed = float(traci.vehicle.getSpeed(veh_id))
            if pos_start <= veh_pos <= pos_end and speed <= 0.2:
                return veh_id
    except Exception:
        pass
    return None


def run_pipeline(
    scenario_key: str,
    *,
    gui: bool = False,
    max_steps: int = 3600,
    t1: float = 3.0,
    t2: float = 0.2,
    t3: float = 9.0,
    persistence: int = 2,
    output_dir: Optional[Path] = None,
) -> dict[str, Any]:
    """Execute the complete integrated AID simulation pipeline for one scenario."""
    traci = load_traci()
    spec = SCENARIOS[scenario_key]
    out_dir = output_dir or (PROJECT_DIR / "output" / "integrated_run" / spec.scenario_id)
    out_dir.mkdir(parents=True, exist_ok=True)

    scenario_seed = BASE_SEED + spec.seed_offset
    run_cfg = prepare_scenario_files(spec, out_dir)

    print(f"\n{Style.BOLD}{Style.CYAN}======================================================================{Style.RESET}")
    print(f"{Style.BOLD}KHOI DONG PIPELINE: {spec.title} (ID: {spec.scenario_id}){Style.RESET}")
    print(
        f"{Style.DIM}Algo: {ALGO_SOURCE} (T1={t1}, T2={t2}, T3={t3}, P={persistence}) | "
        f"Seed={scenario_seed} | GUI={gui}{Style.RESET}"
    )
    print(f"{Style.BOLD}{Style.CYAN}======================================================================{Style.RESET}\n")

    incident_config = (
        replace(spec.injector_config, seed=scenario_seed)
        if spec.injector_config is not None and getattr(spec.injector_config, "enabled", True)
        else None
    )
    injector = IncidentInjector(incident_config, scenario_id=spec.scenario_id) if incident_config else None
    california = CaliforniaAlgorithm(t1=t1, t2=t2, t3=t3, persistence_limit=persistence)
    visualizer = Visualizer(output_dir=out_dir, enable_gui_effects=gui)

    binary = resolve_sumo_binary(gui=gui)
    sumo_cmd = [
        binary,
        "-c", str(run_cfg),
        "--no-step-log", "true",
        "--duration-log.disable", "true",
        "--seed", str(scenario_seed),
    ]
    if gui:
        sumo_cmd.extend(["--start", "--quit-on-end"])

    traci.start(sumo_cmd)
    sim_results_file = out_dir / "simulation_results.csv"
    results_records: list[dict[str, Any]] = []
    prev_alarm_state: dict[str, bool] = {}

    incident_start_sim_time: Optional[float] = None
    incident_release_sim_time: Optional[float] = None
    incident_veh_id: Optional[str] = None
    incident_lane_idx: Optional[int] = None
    incident_segment_idx: Optional[int] = None

    first_matched_detection_time: Optional[float] = None
    alarm_decisions = 0
    alarm_episodes = 0

    try:
        step = 0
        sampling_interval = 30
        was_active = False

        while step < max_steps and traci.simulation.getMinExpectedNumber() > 0:
            traci.simulationStep()
            sim_time = float(traci.simulation.getTime())

            # 1. Step Member 2's Incident Injector
            if injector is not None:
                injector.step(traci, sim_time)
                if injector.is_active and not was_active:
                    was_active = True
                    summary_now = injector.summary()
                    incident_start_sim_time = summary_now.get("actual_start_time")
                    incident_veh_id = summary_now.get("vehicle_id")
                    lane_id = summary_now.get("lane_id") or ""
                    pos_m = summary_now.get("actual_position_m")
                    if "_" in lane_id:
                        incident_lane_idx = int(lane_id.rsplit("_", 1)[1])
                    if pos_m is not None:
                        for s_idx in range(1, len(STATION_KEYS)):
                            if STATION_POSITIONS[f"S{s_idx}"] < float(pos_m) <= STATION_POSITIONS[f"S{s_idx + 1}"]:
                                incident_segment_idx = s_idx
                                break
                elif was_active and not injector.is_active:
                    was_active = False
                    incident_release_sim_time = sim_time
                    if incident_veh_id:
                        visualizer.reset_vehicle_color(traci, incident_veh_id)

            # 2. Periodic AID evaluation across all 18 station-lane pairs (every 30s)
            if int(sim_time) % sampling_interval == 0 and sim_time > 0:
                for s_idx in range(1, len(STATION_KEYS)):
                    up_st = f"S{s_idx}"
                    down_st = f"S{s_idx + 1}"
                    pos_range = (STATION_POSITIONS[up_st], STATION_POSITIONS[down_st])

                    for lane_idx in LANES:
                        up_id = f"{up_st}_L{lane_idx}"
                        down_id = f"{down_st}_L{lane_idx}"
                        pair_key = f"pair_{up_id}_{down_id}_L{lane_idx}"

                        try:
                            occ_up = max(0.0, float(traci.inductionloop.getLastIntervalOccupancy(up_id)))
                            occ_down = max(0.0, float(traci.inductionloop.getLastIntervalOccupancy(down_id)))
                        except Exception:
                            occ_up, occ_down = 0.0, 0.0

                        docc = occ_up - occ_down
                        occrdf = (docc / occ_up) if occ_up > 0 else 0.0
                        is_alarm = bool(california.evaluate_incident(pair_key, occ_up, occ_down))
                        is_onset = is_alarm and not prev_alarm_state.get(pair_key, False)
                        prev_alarm_state[pair_key] = is_alarm

                        if is_alarm:
                            alarm_decisions += 1

                        is_ground_truth = bool(
                            incident_start_sim_time is not None
                            and s_idx == incident_segment_idx
                            and lane_idx == incident_lane_idx
                            and incident_start_sim_time < sim_time <= (incident_release_sim_time or float("inf"))
                        )

                        if is_onset:
                            alarm_episodes += 1
                            if is_ground_truth and first_matched_detection_time is None:
                                first_matched_detection_time = sim_time

                            detected_veh = find_stopped_vehicle_in_segment(
                                traci,
                                lane_idx,
                                pos_range[0],
                                pos_range[1],
                                injected_veh_id=incident_veh_id if is_ground_truth else None,
                            )
                            if detected_veh:
                                visualizer.highlight_incident_vehicle(traci, detected_veh)

                            visualizer.log_incident_console(
                                sim_time=sim_time,
                                station_upstream=up_id,
                                station_downstream=down_id,
                                position_range=pos_range,
                                vehicle_id=detected_veh,
                                docc=docc,
                                occrdf=occrdf,
                                severity="CRITICAL" if is_ground_truth else "WARNING",
                                is_confirmed=True,
                                lane=f"L{lane_idx}",
                            )

                        results_records.append({
                            "sim_time": sim_time,
                            "pair": f"{up_id}-{down_id}",
                            "lane": f"L{lane_idx}",
                            "occ_upstream": f"{occ_up:.2f}",
                            "occ_downstream": f"{occ_down:.2f}",
                            "docc": f"{docc:.2f}",
                            "occrdf": f"{occrdf:.2f}",
                            "alarm": is_alarm,
                            "alarm_onset": is_onset,
                            "ground_truth_positive": is_ground_truth,
                            "incident_active": injector.is_active if injector else False,
                        })

            step += 1

        if injector is not None:
            injector.finalize(traci, float(traci.simulation.getTime()))
    finally:
        if injector is not None:
            injector.write_csv(out_dir / "incident_events.csv")
        traci.close()

    # Export logs and simulation results
    visualizer.write_csv("visualizer_alerts.csv")
    with sim_results_file.open("w", newline="", encoding="utf-8-sig") as f:
        if results_records:
            writer = csv.DictWriter(f, fieldnames=list(results_records[0].keys()))
            writer.writeheader()
            writer.writerows(results_records)

    ttd = (
        (first_matched_detection_time - incident_start_sim_time)
        if (first_matched_detection_time is not None and incident_start_sim_time is not None)
        else None
    )

    print(f"\n{Style.BOLD}{Style.GREEN}=== HOAN THANH MO PHONG: {spec.scenario_id} ==={Style.RESET}")
    print(f"- File ket qua        : {sim_results_file}")
    if incident_start_sim_time is not None:
        seg_label = f"S{incident_segment_idx}_L{incident_lane_idx}-S{incident_segment_idx + 1}_L{incident_lane_idx}"
        print(f"- Su co tiem thuc te  : t = {incident_start_sim_time:.1f}s (tai {seg_label}, xe {incident_veh_id})")
        if first_matched_detection_time is not None and ttd is not None:
            print(f"- Phat hien dung nhan : t = {first_matched_detection_time:.1f}s -> TTD = {ttd:.1f}s")
        else:
            print(f"- Phat hien dung nhan : {Style.YELLOW}Khong phat hien duoc (bo sot su co){Style.RESET}")
    else:
        print("- Su co tiem thuc te  : Khong tiem (Kich ban doi chung)")
    print(f"- Tong dot canh bao   : {alarm_episodes} dot ({alarm_decisions} quyet dinh duong tinh)")
    print("======================================================================\n")

    return {
        "scenario_id": spec.scenario_id,
        "incident_start": incident_start_sim_time,
        "first_matched_detection": first_matched_detection_time,
        "ttd_seconds": ttd,
        "alarm_episodes": alarm_episodes,
        "alarm_decisions": alarm_decisions,
        "results_file": str(sim_results_file),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="ITS_Group3 Main Integration Pipeline (Thanh vien 5)")
    parser.add_argument(
        "--scenario",
        choices=["all", "k1", "k2", "k3"],
        default="k1",
        help="Kich ban can chay (k1: Thua + Su co, k2: Dong + Su co, k3: Dong binh thuong, all: Chay ca 3)",
    )
    parser.add_argument("--gui", action="store_true", help="Chay voi giao dien SUMO-GUI")
    parser.add_argument("--duration", type=int, default=3600, help="Thoi luong mo phong toi da (mac dinh: 3600s)")
    parser.add_argument("--t1", type=float, default=3.0, help="Nguong DOCC T1 (mac dinh: 3.0)")
    parser.add_argument("--t2", type=float, default=0.2, help="Nguong OCCRDF T2 (mac dinh: 0.2)")
    parser.add_argument("--t3", type=float, default=9.0, help="Nguong ha luu T3 (mac dinh: 9.0)")
    parser.add_argument("--persistence", type=int, default=2, help="So chu ky ben vung P (mac dinh: 2)")

    args = parser.parse_args()
    load_traci()

    scenarios_to_run = ["k1", "k2", "k3"] if args.scenario == "all" else [args.scenario]
    for sc in scenarios_to_run:
        run_pipeline(
            sc,
            gui=args.gui,
            max_steps=args.duration,
            t1=args.t1,
            t2=args.t2,
            t3=args.t3,
            persistence=args.persistence,
        )


if __name__ == "__main__":
    main()
