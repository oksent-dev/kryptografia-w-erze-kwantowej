# ============================================================
#  Eksperyment 1: faktoryzacja 15 z użyciem Qiskit
# ============================================================

import math
import matplotlib.pyplot as plt
import seaborn as sns
import os
import sys

from utils import DualWriter
from fractions import Fraction
from qiskit import QuantumCircuit, QuantumRegister, ClassicalRegister, transpile
from qiskit_aer import AerSimulator


# ------------------------------------------------------------
# 1. Pomocnicze funkcje klasyczne
# ------------------------------------------------------------


def gcd(a, b):
    """Największy wspólny dzielnik (algorytm Euklidesa)."""
    while b != 0:
        a, b = b, a % b
    return a


def continued_fraction_phase_to_r(measured_value, num_count_qubits, N, a):
    """
    Zamiana zmierzonej fazy na rząd r metodą ułamków łańcuchowych.
    measured_value - wynik pomiaru (int)
    num_count_qubits - liczba kubitów rejestru pomiarowego
    N - liczba faktoryzowana
    a - baza w funkcji f(x) = a^x mod N
    """
    # Faza θ ≈ s / r, gdzie s/r ≈ measured_value / 2^num_count_qubits
    phase = measured_value / (2**num_count_qubits)

    frac = Fraction(phase).limit_denominator(N)
    r = frac.denominator

    if pow(a, r, N) == 1:
        return r
    else:
        for candidate in [r // 2, 2 * r]:
            if candidate > 0 and pow(a, candidate, N) == 1:
                return candidate
    return None


def try_factor_from_r(a, r, N):
    """
    Mając rząd r, spróbuj znaleźć dzielniki N przez gcd(a^{r/2} ± 1, N).
    Zwraca (p, q) lub None.
    """
    if r is None or r % 2 != 0:
        return None

    x = pow(a, r // 2, N)
    cand1 = gcd(x - 1, N)
    cand2 = gcd(x + 1, N)

    for d in [cand1, cand2]:
        if d not in [1, N] and N % d == 0:
            return d, N // d

    return None


# ------------------------------------------------------------
# 2. Obwody modularnej multiplikacji dla N = 15
#    To tzw. "skompilowany" Shor: używamy ręcznie zdefiniowanych
#    jednostek M_{a} mod 15, jak w oficjalnym tutorialu IBM.
# ------------------------------------------------------------


def c_amod15(a, power):
    """
    Zwraca obwód wykonujący kontrolowaną operację:
    |x> -> |(a^(2^power) * x) mod 15>
    na 4-kubitowym rejestrze (N=15 ma 4 bity).
    Wykorzystujemy fakt, że dla N=15 i małych a
    można ręcznie zakodować permutacje bramkami X i CX.
    """
    if a not in [2, 4, 7, 8, 11, 13]:
        raise ValueError("Dla N=15 wybierz a z {2,4,7,8,11,13} i gcd(a,15)=1.")

    qc = QuantumCircuit(4, name=f"{a}^{2**power} mod 15")

    # Poniżej wykorzystujemy znane permutacje dla N=15.
    # Są to hard-coded permutacje, aby nie budować ogólnej modular exponentiation.
    # Rozpisanie wzięte z wersji popularnych implementacji Shora dla 15.

    # Dla każdej pary (a, power) permutacja rejestru wygląda inaczej.
    # Poniższy kod jest jedną z powszechnie stosowanych kompilacji.
    if a == 2:
        if power == 0:
            # 2^1 mod 15 = 2
            qc.swap(0, 1)
            qc.swap(1, 2)
            qc.swap(2, 3)
        elif power == 1:
            # 2^2 mod 15 = 4
            qc.swap(1, 3)
            qc.swap(0, 2)
        elif power == 2:
            pass
        else:
            pass
    elif a == 4:
        if power == 0:
            # 4^1 mod 15 = 4
            qc.swap(0, 2)
            qc.swap(1, 3)
        elif power == 1:
            # 4^2 mod 15 = 1
            pass
        else:
            pass
    elif a == 7:
        if power == 0:
            # 7^1 mod 15 = 7
            qc.swap(0, 3)
            qc.swap(1, 2)
        elif power == 1:
            # 7^2 mod 15 = 4
            qc.swap(0, 2)
            qc.swap(1, 3)
        elif power == 2:
            # 7^4 mod 15 = 1
            pass
        else:
            pass
    elif a == 8:
        if power == 0:
            # 8^1 mod 15 = 8
            qc.swap(1, 3)
            qc.swap(0, 2)
        elif power == 1:
            # 8^2 mod 15 = 4
            qc.swap(0, 2)
            qc.swap(1, 3)
        elif power == 2:
            # 8^4 mod 15 = 1
            pass
        else:
            pass
    elif a == 11:
        if power == 0:
            # 11^1 mod 15 = 11
            qc.swap(0, 3)
            qc.swap(1, 2)
        elif power == 1:
            # 11^2 mod 15 = 1
            pass
        else:
            pass
    elif a == 13:
        if power == 0:
            # 13^1 mod 15 = 13
            qc.swap(0, 1)
            qc.swap(1, 2)
            qc.swap(2, 3)
        elif power == 1:
            # 13^2 mod 15 = 4
            qc.swap(0, 2)
            qc.swap(1, 3)
        elif power == 2:
            # 13^4 mod 15 = 1
            pass
        else:
            pass

    qc = qc.to_gate()
    qc.name = f"{a}^{2**power} mod 15"
    return qc.control(1)


# ------------------------------------------------------------
# 3. Obwód odwróconej QFT na rejestrze pomiarowym
# ------------------------------------------------------------


def inverse_qft(num_qubits):
    """Obwód odwróconej QFT na num_qubits kubitach."""
    qc = QuantumCircuit(num_qubits, name="QFT†")

    # Odwrócony porządek kubitów (SWAP)
    for q in range(num_qubits // 2):
        qc.swap(q, num_qubits - q - 1)

    for j in range(num_qubits):
        for k in range(j):
            qc.cp(-math.pi / float(2 ** (j - k)), k, j)
        qc.h(j)

    return qc.to_gate()


# ------------------------------------------------------------
# 4. Budowa pełnego obwodu Shora dla N=15
# ------------------------------------------------------------


def build_shor_circuit(N=15, a=2):
    """
    Buduje obwód Shora dla faktoryzacji liczby N=15 z bazą a.
    Zwraca (circuit, num_count_qubits).
    """
    num_target = 4
    num_count = 2 * num_target

    count_qubits = QuantumRegister(num_count, name="count")
    target_qubits = QuantumRegister(num_target, name="target")
    classical_bits = ClassicalRegister(num_count, name="c")

    qc = QuantumCircuit(count_qubits, target_qubits, classical_bits)

    # 1. Inicjalizacja target = |1>
    qc.x(target_qubits[0])

    # 2. Hadamardy na rejestrze pomiarowym: superpozycja
    qc.h(count_qubits)

    # 3. Kontrolowana modularna eksponentacja: a^{2^k} mod N
    for k in range(num_count):
        power = k
        camod = c_amod15(a, power)
        qc.append(camod, [count_qubits[k]] + list(target_qubits))

    # 4. Odwrócona QFT na rejestrze count_qubits
    iqft_gate = inverse_qft(num_count)
    qc.append(iqft_gate, count_qubits)

    # 5. Pomiar rejestru count_qubits
    qc.measure(count_qubits, classical_bits)

    return qc, num_count


# ------------------------------------------------------------
# 5. Wykonanie algorytmu Shora i wyznaczenie dzielników
# ------------------------------------------------------------


def run_shor_experiment(N=15, a=2, shots=1024, max_attempts=10, draw_histograms=True):
    """
    Uruchom Shora dla N i a:
     - buduje obwód,
     - uruchamia symulację,
     - analizuje pomiary,
     - próbuje wyznaczyć dzielniki,
     - powtarza max_attempts razy aż znajdzie niebanalne czynniki.
    Zwraca słownik z wynikami.
    """
    if gcd(a, N) != 1:
        raise ValueError(f"gcd({a}, {N}) != 1, wybierz inną bazę a.")

    simulator = AerSimulator()

    all_histograms = []
    success_factors = None
    success_r = None
    success_measurement = None

    attempt = 0
    while attempt < max_attempts and success_factors is None:
        print(f"\n===== Próba {attempt} (N={N}, a={a}) =====")

        qc, num_count = build_shor_circuit(N, a)
        tqc = transpile(qc, simulator, optimization_level=2)

        job = simulator.run(tqc, shots=shots)
        result = job.result()
        counts = result.get_counts()

        print(f"Liczba różnych wyników pomiaru: {len(counts)}")
        all_histograms.append(counts)

        sorted_counts = sorted(counts.items(), key=lambda x: x[1], reverse=True)
        print("Top 5 wyników pomiaru (bitstring : liczba):")
        for s, c in sorted_counts[:5]:
            print(f"  {s} : {c}")

        for bitstring, count_shots in sorted_counts:
            measured_int = int(bitstring, 2)
            print(f"\nAnaliza bitstringu: {bitstring}, wartość = {measured_int}")

            r = continued_fraction_phase_to_r(measured_int, num_count, N, a)
            print(f"  Szacowany rząd r = {r}")

            if r is None:
                continue

            factors = try_factor_from_r(a, r, N)
            if factors is not None:
                p, q = factors
                print(f"*** ZNALEZIONO NIEBANALNE DZIELNIKI: {p} i {q} ***")
                success_factors = (p, q)
                success_r = r
                success_measurement = bitstring
                break

        attempt += 1

    # Rysowanie histogramów
    if draw_histograms and all_histograms:
        sns.set_theme(style="whitegrid", palette="viridis")

        n = len(all_histograms)
        fig, axes = plt.subplots(n, 1, figsize=(10, 6 * n), squeeze=False)
        axes_flat = axes.flatten()

        for i, h in enumerate(all_histograms):
            ax = axes_flat[i]

            # Sortowanie według wartości dziesiętnej bitstringu
            sorted_items = sorted(h.items(), key=lambda x: int(x[0], 2))

            bitstrings = [item[0] for item in sorted_items]
            counts_val = [item[1] for item in sorted_items]
            decimal_vals = [str(int(b, 2)) for b in bitstrings]

            x_labels = [f"{b}\n({d})" for b, d in zip(bitstrings, decimal_vals)]

            sns.barplot(
                x=x_labels,
                y=counts_val,
                hue=x_labels,
                ax=ax,
                palette="viridis",
                legend=False,
            )

            ax.set_ylabel("Liczba zliczeń (Counts)", fontsize=12)
            ax.set_xlabel("Wynik pomiaru: Bitstring (Wartość dziesiętna)", fontsize=12)
            ax.set_title("")

            for j, v in enumerate(counts_val):
                ax.text(
                    j,
                    v + max(counts_val) * 0.01,
                    str(v),
                    ha="center",
                    va="bottom",
                    fontsize=10,
                )

        plt.tight_layout()

        if os.path.exists("output"):
            chart_path = os.path.join("output", "shor_histogram.png")
            plt.savefig(chart_path, dpi=300)
            print(f"[INFO] Wykres zapisano do pliku: {chart_path}")

        plt.show()

    return {
        "N": N,
        "a": a,
        "success_factors": success_factors,
        "success_r": success_r,
        "success_measurement": success_measurement,
        "attempts": attempt,
        "histograms": all_histograms,
    }


if __name__ == "__main__":
    output_dir = "output_exp1"
    os.makedirs(output_dir, exist_ok=True)
    output_file = os.path.join(output_dir, "shor_experiment_results.txt")

    original_stdout = sys.stdout
    dual_writer = DualWriter(output_file)
    sys.stdout = dual_writer

    try:
        # Parametry eksperymentu:
        N = 15
        # Dla N=15 poprawne bazy a to: 2, 4, 7, 8, 11, 13 (względnie pierwsze z 15).
        a = 2
        shots = 1024
        max_attempts = 5

        print("===============================================")
        print("  Shor - symulacja faktoryzacji liczby 15")
        print("===============================================")
        print(f"N = {N}, a = {a}, shots = {shots}, max_attempts = {max_attempts}")

        results = run_shor_experiment(
            N=N, a=a, shots=shots, max_attempts=max_attempts, draw_histograms=True
        )

        print("\n===============================================")
        print("  PODSUMOWANIE EKSPERYMENTU")
        print("===============================================")
        if results["success_factors"] is not None:
            p, q = results["success_factors"]
            print(f"Znalezione dzielniki N={N}: p={p}, q={q}")
            print(f"Rząd r = {results['success_r']}")
            print(f"Bitstring powiązany z sukcesem: {results['success_measurement']}")
            print(f"Liczba prób: {results['attempts']}")
        else:
            print(
                "Nie udało się znaleźć niebanalnych dzielników w zadanej liczbie prób."
            )

    finally:
        sys.stdout = original_stdout
        dual_writer.close()
        print(f"\n[INFO] Wyniki zapisano do pliku: {output_file}")
