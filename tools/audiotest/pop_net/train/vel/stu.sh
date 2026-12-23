#!/bin/bash
cd /home/user/work/vel
P="setsid nohup ../venv/bin/python -u train2.py --arch tcn --ne 48 --d 48 --h 24 --att 1 --head 96 --deep 1 --drop 0 --grid 0.3 --teach teach3.pkl --lam 2.5 --th 2"
pgrep -f "tag S5" >/dev/null || $P --tag S5 --ep 40 --seed 11 >> log_S5.txt 2>&1 < /dev/null &
pgrep -f "tag S6" >/dev/null || $P --tag S6 --ep 22 --seed 12 --init ck_HB.pt --lr 0.002 --pct 0.05 >> log_S6.txt 2>&1 < /dev/null &
