#!/bin/bash
export PATH=/data/vboxuser/Work/rpg-based-simulation/.venv/bin:$PATH PYTHONDONTWRITEBYTECODE=1
for a in "treat 257507433c5d28852e32beaf9786aab7e0dd50d1" "ctrl 49e3302ab5a9a70c0ed030cd410a3ebf339d06f0"; do
  set -- $a
  python -B /data/vboxuser/8b-spread.py /data/vboxuser/8b-spread-$1 $2 > /data/vboxuser/8b-spread-$1.log 2>&1
  echo "SPREAD $1 DONE rc=$?" >> /data/vboxuser/8b-spread.log
done
