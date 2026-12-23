#!/bin/zsh
# the shop front with the cat in its window, then every look for every scene and layout; carries on where it left off
cd ${0:h}; PY=(~/.venvs/blender/bin/python -W ignore); C=~/Library/Caches
for v in "street 1300" "street-tall 1500"; do
  set -- ${=v}; $PY scene.py cafe $1 --try --h $2 --s 80 --hairs 120000 2>&1 | grep -i "error\|line [0-9]"; cp $C/cat/cafe/$1-try.exr $C/cafe/full/$1.exr
done
$PY ../cafe/build.py --develop street street-tall 2>&1 | grep -i "error\|line [0-9]"; echo "front done"
for v in "station rest 1400" "room rest 1400" "room rest-tall 1700" "station rest-tall 1700" "cafe rest-tall 1700"; do
  set -- ${=v}; s=$SECONDS; $PY scene.py $1 $2 --looks --h $3 --s 56 --hairs 100000 2>&1 | grep --line-buffered -i "error\|boxes\|line [0-9]"
  $PY develop_looks.py $1:$2 2>&1 | grep -i "error\|edge\|line [0-9]"; echo "$1 $2 done: $(ls $C/cat/$1/$2/*.exr | wc -l) pictures, $((SECONDS - s)) s"
done
