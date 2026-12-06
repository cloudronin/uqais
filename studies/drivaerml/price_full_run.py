"""Price the full work package E run from the GPU cost pilot's measured numbers.

    python studies/drivaerml/price_full_run.py [--pilot-spend DOLLARS]

Every input is labeled: measured (GPU pilot, 2026-12-06, instance 64358730, results in
pilot_results_gpu.txt), arithmetic (counts from split.json), offer (Vast listing in
vast_offers.txt), or estimate (not measured). Standard library only.
"""
import argparse
import math

# Measured in the GPU pilot (2x H200, machine 156634)
STEP_S = (10.294 + 10.258 + 10.226 + 10.291) / 4 / 10  # s per training step: epochs 2-3 of runs A and B, 10 steps each
VAL_S = (4.32 + 4.255 + 4.395 + 4.181 + 4.262 + 4.315) / 6  # s per validation pass on the 10 monitoring cars
WARMUP_S = (16.123 + 11.892) / 2 - 10.267  # extra seconds in epoch 1
DOWN_BPS = 15_930_600_922 / 39.1  # bytes/s, 8 streams
CAR_BYTES = (763_116_594 + 15_930_600_922) / 20  # surface files per car
PREP_S_PER_CAR = 40.4 / 20  # wall seconds per car, 8 at a time
STATS_S_20 = 16.0  # scaling factors on 20 cars
NPZ_BYTES_PER_CAR = 8_252_239_728 / 20
INFER_S_PER_CAR = (75.8 + 82.4) / 2  # one car per call, model load included (an upper bound per car)
ENV_S = 77.0
CKPT_BYTES = 40_384_647 + 72_810_527

# Arithmetic from split.json
TRAIN, IN_RANGE, OUT_RANGE = 339, 48, 97
STEPS = math.ceil(TRAIN / 2)  # per GPU per epoch, 2 GPUs, batch 1 (the pilot measured 10 for 20 cars)

# Offer (machine 156634, bid) and the plan
GPU_RATE = 2.90  # $/h, our bid
DISK_GB = 800
DISK_RATE = 0.19737 * DISK_GB / 730  # $/h
DOWN_COST_PER_GB = 0.002570
CAP, STOP_LINE, MAX_EPOCHS = 120.0, 108.0, 500

# Estimates (not measured)
STARTUP_H = 0.10  # image pull, apt, clone, env (env alone measured 77 s)
CONTROLS_H = 0.10  # integration control on 145 cars, on the CPU
COPY_TEARDOWN_H = 0.25
SLACK_H = 0.25  # gaps between steps
STATS_S = STATS_S_20 * TRAIN / 20  # assumed linear in cars


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pilot-spend", type=float, default=0.0, help="what the pilot cost, from the Vast credit")
    a = ap.parse_args()
    rate = GPU_RATE + DISK_RATE
    cars = TRAIN + IN_RANGE + OUT_RANGE
    down_gb = cars * CAR_BYTES / 1e9
    epoch_s = STEPS * STEP_S + VAL_S
    fixed = {
        "startup and environment (estimate)": STARTUP_H,
        f"download {cars} cars, {down_gb:.0f} GB at {DOWN_BPS / 1e6:.0f} MB/s (measured speed)": down_gb * 1e9 / DOWN_BPS / 3600,
        f"prep {TRAIN} training cars at {PREP_S_PER_CAR:.2f} s each (measured)": TRAIN * PREP_S_PER_CAR / 3600,
        f"scaling factors, {STATS_S:.0f} s (scaled from 20 cars: estimate)": STATS_S / 3600,
        "first-epoch warm-up (measured)": WARMUP_S / 3600,
        f"inference {IN_RANGE + OUT_RANGE} cars at {INFER_S_PER_CAR:.0f} s each, one GPU (measured per car)": (IN_RANGE + OUT_RANGE) * INFER_S_PER_CAR / 3600,
        "integration control (estimate)": CONTROLS_H,
        "copy off and teardown (estimate)": COPY_TEARDOWN_H,
        "gaps between steps (estimate)": SLACK_H,
    }
    fixed_h = sum(fixed.values())
    down_cost = down_gb * DOWN_COST_PER_GB
    print(f"rate: ${GPU_RATE:.2f}/h bid + ${DISK_RATE:.3f}/h for {DISK_GB} GB disk = ${rate:.3f}/h")
    print(f"step {STEP_S:.4f} s x {STEPS} steps + validation {VAL_S:.2f} s = {epoch_s:.1f} s per epoch"
          f" = ${epoch_s / 3600 * rate:.4f} per epoch")
    print("fixed hours:")
    for k, v in fixed.items():
        print(f"  {v:6.3f} h  {k}")
    print(f"  {fixed_h:6.3f} h  total = ${fixed_h * rate:.2f}, plus download ${down_cost:.2f}")
    room = STOP_LINE - a.pilot_spend - fixed_h * rate - down_cost
    fit = int(room / (epoch_s / 3600 * rate))
    epochs = min(fit, MAX_EPOCHS)
    train_h = epochs * epoch_s / 3600
    run = (train_h + fixed_h) * rate + down_cost
    print(f"room for training under ${STOP_LINE:.0f}: ${STOP_LINE:.0f} - ${a.pilot_spend:.2f} pilot"
          f" - ${fixed_h * rate:.2f} fixed - ${down_cost:.2f} download = ${room:.2f} -> {fit} epochs fit;"
          f" the rule caps at {MAX_EPOCHS} -> {epochs} epochs")
    print(f"{epochs} epochs = {train_h:.2f} h training. Full run: ({train_h:.2f} + {fixed_h:.2f}) h x ${rate:.3f}"
          f" + ${down_cost:.2f} = ${run:.2f}")
    print(f"E total with the pilot: ${run + a.pilot_spend:.2f} of ${CAP:.0f}"
          f" (stop line ${STOP_LINE:.0f}; margin ${STOP_LINE - run - a.pilot_spend:.2f})")
    for slow in (1.10, 1.20):
        r = (train_h * slow + fixed_h) * rate + down_cost + a.pilot_spend
        print(f"  if steps run {round((slow - 1) * 100)}% slower at full scale: ${r:.2f}")
    print(f"a training rerun would add about ${train_h * rate:.2f}")
    ckpt_every = max(1, round(1800 / epoch_s))
    print(f"checkpoint every {ckpt_every} epochs (about {ckpt_every * epoch_s / 60:.0f} min);"
          f" {epochs // ckpt_every} saves x {CKPT_BYTES / 1e6:.0f} MB = {epochs // ckpt_every * CKPT_BYTES / 1e9:.1f} GB")
    print(f"disk: {down_gb:.0f} GB raw + {TRAIN * NPZ_BYTES_PER_CAR / 1e9:.0f} GB npz + checkpoints"
          f" + predicted files (deleted after scoring) within {DISK_GB} GB")


if __name__ == "__main__":
    main()
