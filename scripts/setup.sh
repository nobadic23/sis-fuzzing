#!/usr/bin/env bash
set -euo pipefail

echo "=== FUZZING PROJEKT: INSTALACIJA ALATA ==="

#osvjezavanje popisa paketa
sudo apt-get update

#instalacija potrebnih alatsa
sudo apt-get install -y \
	build-essential \
	clang \
	git \
	make \
	python3 \
	python3-venv \
	gdb \
	afl++ \
	binutils \
	gcovr \

echo ""
echo "=== PROVJERA INSTALACIJE ==="

gcc --version | head -n 1 
clang --version | head -n 1
python3 --version
git --version
dpkg-query -W afl++

echo "" 
echo "=== PROVJERA ALF++ ALATA ==="

command -v afl-fuzz
command -v afl-cc
command -v afl-tmin

echo ""
echo "=== INSTALCIJA ZAVRSENA ==="
