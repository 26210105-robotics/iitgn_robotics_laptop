#!/usr/bin/env python3
"""
SUMMARY: plot a recorded CSV (joint angles and hand position) - no robot needed
Works with: any CSV from `franka record` or 08_record_while_moving.py

    python3 09_plot_csv.py my_run.csv          # saves my_run.png (and shows it)
"""
import csv
import os
import sys

import matplotlib

if not os.environ.get('DISPLAY'):
    matplotlib.use('Agg')          # no screen (e.g. over ssh): just save the PNG
import matplotlib.pyplot as plt    # noqa: E402

path = sys.argv[1] if len(sys.argv) > 1 else 'my_run.csv'
with open(path, newline='') as f:
    rows = list(csv.DictReader(f))
if not rows:
    raise SystemExit(f'{path} has no data rows')


def column(name):
    return [float(r[name]) if r[name] != '' else float('nan') for r in rows]


t = column('time_s')
fig, (ax1, ax2) = plt.subplots(2, 1, sharex=True, figsize=(9, 6))
for i in range(1, 8):
    ax1.plot(t, column(f'q{i}'), label=f'joint {i}')
ax1.set_ylabel('joint angle [rad]')
ax1.legend(ncol=4, fontsize=8)
for axis in 'xyz':
    ax2.plot(t, column(f'ee_{axis}'), label=f'hand {axis}')
ax2.set_ylabel('hand position [m]')
ax2.set_xlabel('time [s]')
ax2.legend(fontsize=8)
fig.tight_layout()

png = os.path.splitext(path)[0] + '.png'
fig.savefig(png, dpi=120)
print('saved', png)
if os.environ.get('DISPLAY'):
    plt.show()
