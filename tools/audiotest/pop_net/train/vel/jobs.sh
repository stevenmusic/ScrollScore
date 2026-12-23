#!/bin/bash
# restartable: each job resumes from rs_<tag>.pt; finished jobs leave done_<tag>
cd /home/user/work/vel;P="/home/user/work/venv/bin/python -u"
j(){ t=$1;shift;[ -e done_$t ]||pgrep -f "tag $t " >/dev/null||(setsid nohup $P train2.py --tag $t "$@" >>log_$t.txt 2>&1 && touch done_$t)& }
j KA2 --arch tcn --ep 10 --ne 64 --d 128 --h 64 --att 1 --head 96 --drop 0.15 --grid 0.2 --init ck_KA.pt --lr 0.0012 --pct 0.03 --seed 5
j KC2 --arch tcn --ep 28 --ne 48 --d 64 --h 32 --att 1 --head 64 --drop 0.1 --grid 0.3 --init ck_KC.pt --lr 0.0025 --pct 0.03 --seed 6
j KB2 --arch gru --ep 16 --ne 48 --d 96 --h 64 --att 1 --head 64 --drop 0.1 --grid 0.2 --init ck_KB.pt --lr 0.0025 --pct 0.03 --seed 7
[ -e gbtp.pkl ]||pgrep -f gbtpred.py >/dev/null||(setsid nohup $P gbtpred.py >gbtp.log 2>&1 &)
