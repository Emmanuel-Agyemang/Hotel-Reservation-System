#!/bin/sh

set -e

cd "$(dirname "$0")/.."

echo "Compiling Hotel Reservation System..."

mkdir -p out

find src -name "*.java" > out/sources.txt

javac --release 17 -d out @out/sources.txt

echo "Build completed successfully."
echo "Run with: java -cp out hotel.Main"