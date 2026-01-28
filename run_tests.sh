#!/bin/bash

echo "==============================================================================="
echo "MCP-NETSIM - TEST RUNNER"
echo "==============================================================================="
echo ""

echo "1. Running unit tests..."
python3 -m pytest tests/ -v --tb=short
echo ""

echo "2. Testing CLI..."
python3 main.py --help > /dev/null 2>&1
if [ $? -eq 0 ]; then
    echo "✓ CLI works"
else
    echo "✗ CLI failed"
fi
echo ""

echo "3. Running normal scenario..."
python3 main.py --scenario normal --quiet --no-save > /tmp/sim_output.txt 2>&1
if [ $? -eq 0 ]; then
    echo "✓ Simulation completed"
    grep "Coût total" /tmp/sim_output.txt | tail -1
else
    echo "✗ Simulation failed"
fi
echo ""

echo "==============================================================================="
echo "To run web interface, use:"
echo "python3 -m streamlit run app.py"
echo "==============================================================================="
