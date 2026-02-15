[![pl](https://img.shields.io/badge/lang-pl-red.svg)](README.pl.md)

# Cryptography in the Age of Quantum Computing

This repository contains the experimental part of the Master's thesis titled **"Cryptography in the Age of Quantum Computing"**. The project demonstrates the impact of quantum computing on modern cryptography through three key experiments: a simulation of Shor's algorithm, benchmarking of Post-Quantum Cryptography (PQC) algorithms, and a simulation of the BB84 Quantum Key Distribution protocol.

## 📌 Technology Stack

The project is implemented in **Python 3.12.4**, utilizing a virtual environment for dependency isolation.

**Key Libraries:**

- **Qiskit & Qiskit Aer**: Used for designing and simulating quantum circuits (Shor's Algorithm, BB84). The Aer simulator models quantum noise and errors.
- **liboqs-python**: A Python wrapper for `liboqs`, providing implementations of NIST-standardized Post-Quantum algorithms (ML-KEM, ML-DSA, SLH-DSA).
- **Cryptography**: A standard library used for benchmarking classical algorithms (RSA, ECDSA, AES-256 CBC) against their quantum-resistant counterparts.
- **NumPy & Pandas**: Used for data collection, aggregation, and statistical analysis.
- **Matplotlib & Seaborn**: Employed for generating visualizations, including histograms and performance comparison charts.

## 🚀 Installation & Setup

1.  **Clone the repository:**

    ```bash
    git clone https://github.com/oksent-dev/kryptografia-w-erze-kwantowej.git
    cd kryptografia-w-erze-kwantowej
    ```

2.  **Create and activate a virtual environment:**
    - Windows:
      ```powershell
      python -m venv venv
      .\venv\Scripts\Activate.ps1
      ```
    - Linux/MacOS:
      ```bash
      python3 -m venv venv
      source venv/bin/activate
      ```

3.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```
    _Note: `liboqs` must be installed on your system for `liboqs-python` to work correctly. See [Open Quantum Safe](https://openquantumsafe.org/) for instructions._

## 🧪 Experiments

### Experiment 1: Shor's Algorithm Simulation

**File:** `exp1_shor.py`
Simulates Shor's algorithm using Qiskit to factor the integer N=15. It demonstrates the quantum advantage in integer factorization, which poses a threat to RSA encryption.

- **Key Features:** Implementation of modular exponentiation circuits, Quantum Phase Estimation (QPE), and continued fractions analysis.
- **Output:** `output_exp1/` (logs and histograms).

### Experiment 2: Post-Quantum Cryptography Benchmark

**File:** `exp2_pqc_benchmark.py`
Compares the performance of classical algorithms (RSA, ECDSA) against NIST-selected Post-Quantum algorithms (ML-KEM, ML-DSA, SLH-DSA).

- **Metrics:** Key generation time, encapsulation/signing time, decapsulation/verification time, and key/signature sizes.
- **Output:** `output_exp2/` (CSV results and comparison charts).

### Experiment 3: BB84 Quantum Key Distribution

**File:** `exp3_bb84.py`
Simulates the BB84 protocol for Quantum Key Distribution (QKD). It demonstrates the generation of a shared secret key and the detection of eavesdropping (intercept-resend attack).

- **Key Features:** Qubit encoding/measurement, sifting process, error rate (QBER) estimation, and privacy amplification.
- **Output:** `output_exp3/` (logs, QBER charts, and detection probability analysis).

## ▶️ Usage

To run an experiment, simply execute the corresponding Python script within your virtual environment:

```bash
python exp1_shor.py

python exp2_pqc_benchmark.py

python exp3_bb84.py
```

## 👤 Author

**Paweł Bielecki**
