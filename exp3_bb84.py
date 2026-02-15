# ============================================================
#  Eksperyment 3: Protokół BB84 (Kwantowa Dystrybucja Klucza)
# ============================================================

import os
import sys
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

from qiskit import QuantumCircuit, QuantumRegister, ClassicalRegister
from qiskit_aer import AerSimulator
from utils import DualWriter

# ------------------------------------------------------------
# 1. Klasa protokołu BB84
# ------------------------------------------------------------


class BB84Protocol:
    """
    Symulacja protokołu BB84 z użyciem Qiskit:
    - losowe bity i bazy Alicji
    - kodowanie kubitów
    - kanał kwantowy z opcjonalnym szumem i podsłuchem Ewy (intercept-resend)
    - pomiar Boba w losowych bazach
    - sifting (zostawiamy tylko bity z dopasowanymi bazami)
    - test części bitów (QBER, wykrycie podsłuchu)
    """

    def __init__(self, n_bits=100, random_seed=None):
        self.n_bits = n_bits

        if random_seed is not None:
            np.random.seed(random_seed)

        self.simulator = AerSimulator()

        self.alice_bits = None  # 0/1
        self.alice_bases = None  # 0 = +, 1 = x

        self.bob_bases = None  # 0 = +, 1 = x
        self.bob_measurements = None  # 0/1

        self.sifted_key_alice = []
        self.sifted_key_bob = []

    def alice_prepare_qubits(self):
        """
        Alicja tworzy losowe bity i losowe bazy (Z / X).
        """
        self.alice_bits = np.random.randint(0, 2, self.n_bits)
        self.alice_bases = np.random.randint(0, 2, self.n_bits)

        return self.alice_bits, self.alice_bases

    @staticmethod
    def encode_qubit(bit, basis):
        """
        Kodowanie pojedynczego kubitu zgodnie z BB84:
        Baza Z (+):
            bit 0 -> |0>
            bit 1 -> |1>
        Baza X (x):
            bit 0 -> |+> = H|0>
            bit 1 -> |-> = H|1>
        """
        qr = QuantumRegister(1, "q")
        cr = ClassicalRegister(1, "c")
        circuit = QuantumCircuit(qr, cr)

        if bit == 1:
            circuit.x(qr[0])

        if basis == 1:
            circuit.h(qr[0])

        return circuit

    def quantum_channel(self, circuits, noise_level=0.0, eavesdropper=False):
        """
        Symulacja kanału kwantowego:
        - eavesdropper=True -> Ewa przeprowadza intercept-resend:
          losuje bazę, mierzy, odtwarza kubit i wysyła do Boba.
        - noise_level -> prawdopodobieństwo nałożenia losowej bramki X/Y/Z
        """
        transmitted_circuits = []

        for circuit in circuits:
            qc = circuit.copy()

            if eavesdropper:
                eve_basis = np.random.randint(0, 2)

                if eve_basis == 1:
                    qc.h(0)

                qc.measure(0, 0)

                job = self.simulator.run(qc, shots=1)
                result = job.result()
                counts = result.get_counts()
                eve_bit = int(list(counts.keys())[0])

                qr = QuantumRegister(1, "q")
                cr = ClassicalRegister(1, "c")
                qc_new = QuantumCircuit(qr, cr)

                if eve_bit == 1:
                    qc_new.x(0)
                if eve_basis == 1:
                    qc_new.h(0)

                qc = qc_new

            if noise_level > 0 and np.random.random() < noise_level:
                gate = np.random.choice(["x", "y", "z"])
                if gate == "x":
                    qc.x(0)
                elif gate == "y":
                    qc.y(0)
                else:
                    qc.z(0)

            transmitted_circuits.append(qc)

        return transmitted_circuits

    def bob_measure_qubits(self, circuits):
        """
        Bob losuje bazy i mierzy każdy kubit.
        """
        self.bob_bases = np.random.randint(0, 2, self.n_bits)
        self.bob_measurements = []

        for i, circuit in enumerate(circuits):
            qc = circuit.copy()

            if self.bob_bases[i] == 1:
                qc.h(0)

            qc.measure(0, 0)

            job = self.simulator.run(qc, shots=1)
            result = job.result()
            counts = result.get_counts()
            measured_bit = int(list(counts.keys())[0])

            self.bob_measurements.append(measured_bit)

        return self.bob_measurements, self.bob_bases

    def sift_keys(self):
        """
        Publiczna wymiana informacji o bazach.
        Zostawiamy tylko te pozycje, gdzie bazy Alicji/Boba się zgadzają.
        """
        self.sifted_key_alice = []
        self.sifted_key_bob = []

        for i in range(self.n_bits):
            if self.alice_bases[i] == self.bob_bases[i]:
                self.sifted_key_alice.append(int(self.alice_bits[i]))
                self.sifted_key_bob.append(int(self.bob_measurements[i]))

        return self.sifted_key_alice, self.sifted_key_bob

    def check_eavesdropping(self, sample_size=None, threshold=0.11):
        """
        Porównanie losowej próbki bitów (QBER).
        threshold ~ 0.11 (11%) - granica bezpieczeństwa Shor-Preskill.
        Zwraca (secure, qber).
        """
        if len(self.sifted_key_alice) == 0:
            return False, 1.0

        if sample_size is None:
            sample_size = min(
                max(len(self.sifted_key_alice) // 4, 1), len(self.sifted_key_alice)
            )

        # Zabezpieczenie przed błędem, jeśli klucz jest krótszy niż wymagana próbka
        if sample_size > len(self.sifted_key_alice):
            sample_size = len(self.sifted_key_alice)

        indices = np.random.choice(
            len(self.sifted_key_alice), size=sample_size, replace=False
        )

        mismatches = 0
        for idx in indices:
            if self.sifted_key_alice[idx] != self.sifted_key_bob[idx]:
                mismatches += 1

        qber = mismatches / sample_size if sample_size > 0 else 0.0

        mask = np.ones(len(self.sifted_key_alice), dtype=bool)
        mask[indices] = False

        self.sifted_key_alice = [
            self.sifted_key_alice[i]
            for i in range(len(self.sifted_key_alice))
            if mask[i]
        ]
        self.sifted_key_bob = [
            self.sifted_key_bob[i] for i in range(len(self.sifted_key_bob)) if mask[i]
        ]

        secure = qber <= threshold
        return secure, qber

    def run_protocol(
        self,
        noise_level=0.0,
        eavesdropper=False,
        sample_size=None,
        threshold=0.11,
        verbose=False,
    ):
        """
        Uruchamia cały protokół BB84 i zwraca słownik z metrykami.
        """
        self.alice_prepare_qubits()

        circuits = []
        for bit, basis in zip(self.alice_bits, self.alice_bases):
            circuit = BB84Protocol.encode_qubit(bit, basis)
            circuits.append(circuit)

        transmitted = self.quantum_channel(
            circuits, noise_level=noise_level, eavesdropper=eavesdropper
        )

        self.bob_measure_qubits(transmitted)

        self.sift_keys()

        secure, qber = self.check_eavesdropping(
            sample_size=sample_size, threshold=threshold
        )

        if verbose:
            print("-------------------------------------------------")
            print(f"BB84: noise={noise_level:.2f}, eve={eavesdropper}")
            print(f"Liczba bitów początkowych:   {self.n_bits}")
            print(f"Liczba bitów po siftingu:    {len(self.sifted_key_alice)}")
            print(f"QBER (po próbkowaniu):       {qber:.2%}")
            print(f"Secure (QBER <= {threshold:.0%}): {secure}")
            print("-------------------------------------------------")

        return {
            "secure": secure,
            "qber": qber,
            "initial_bits": self.n_bits,
            "sifted_bits": len(self.sifted_key_alice),
            "final_key_length": len(self.sifted_key_alice),
            "efficiency": (
                len(self.sifted_key_alice) / self.n_bits if self.n_bits > 0 else 0.0
            ),
        }


# ======================================================================
# 2. Funkcje do eksperymentów seryjnych
# ======================================================================


def run_multiple_trials(
    n_trials=50,
    n_bits=200,
    noise_level=0.0,
    eavesdropper=False,
    sample_size=None,
    threshold=0.11,
):
    """
    Uruchamia wiele prób BB84 i zwraca statystyki.
    """
    qber_list = []
    efficiency_list = []
    key_length_list = []
    detected_attacks = 0

    for _ in range(n_trials):
        protocol = BB84Protocol(n_bits=n_bits)
        result = protocol.run_protocol(
            noise_level=noise_level,
            eavesdropper=eavesdropper,
            sample_size=sample_size,
            threshold=threshold,
            verbose=False,
        )

        qber_list.append(result["qber"])
        efficiency_list.append(result["efficiency"])
        key_length_list.append(result["final_key_length"])

        if not result["secure"]:
            detected_attacks += 1

    detection_rate = detected_attacks / n_trials

    summary = {
        "mean_qber": float(np.mean(qber_list)),
        "std_qber": float(np.std(qber_list)),
        "mean_efficiency": float(np.mean(efficiency_list)),
        "std_efficiency": float(np.std(efficiency_list)),
        "mean_key_length": float(np.mean(key_length_list)),
        "std_key_length": float(np.std(key_length_list)),
        "detection_rate": detection_rate,
    }

    return {
        "qber_list": qber_list,
        "efficiency_list": efficiency_list,
        "key_length_list": key_length_list,
        "summary": summary,
    }


def analyze_detection_probability(
    n_bits=500, sample_sizes=None, n_trials=100, threshold=0.11
):
    """
    Analizuje prawdopodobieństwo wykrycia podsłuchu (Ewa) w funkcji
    liczby sprawdzanych bitów (sample_size).
    n_bits=500 zapewnia, że sifted_key > 100 z wysokim prawdopodobieństwem.
    """
    if sample_sizes is None:
        sample_sizes = [10, 20, 30, 50, 72, 100]

    detection_rates = []
    theoretical = []

    for n in sample_sizes:
        detected = 0

        for _ in range(n_trials):
            protocol = BB84Protocol(n_bits=n_bits)
            protocol.alice_prepare_qubits()

            circuits = []
            for bit, basis in zip(protocol.alice_bits, protocol.alice_bases):
                circuits.append(BB84Protocol.encode_qubit(bit, basis))

            # Kanał z podsłuchem
            transmitted = protocol.quantum_channel(
                circuits, noise_level=0.0, eavesdropper=True
            )

            protocol.bob_measure_qubits(transmitted)
            protocol.sift_keys()

            secure, qber = protocol.check_eavesdropping(
                sample_size=n, threshold=threshold
            )

            if not secure:
                detected += 1

        rate = detected / n_trials
        detection_rates.append(rate)
        theoretical.append(1 - (3 / 4) ** n)

    return {
        "sample_sizes": sample_sizes,
        "detection_rates": detection_rates,
        "theoretical": theoretical,
    }


# ======================================================================
# 3. Główna część: scenariusze + wykresy
# ======================================================================


def run_experiment_3(output_dir):
    sns.set_theme(style="whitegrid", context="talk", palette="viridis")

    # Scenariusze podstawowe
    scenarios = [
        ("Idealny kanał", 0.0, False),
        ("Szum 3%", 0.03, False),
        ("Szum 5%", 0.05, False),
        ("Szum 10%", 0.10, False),
        ("Podsłuch (bez szumu)", 0.0, True),
        ("Podsłuch + szum 3%", 0.03, True),
    ]

    n_trials = 50
    n_bits = 200
    threshold = 0.11

    print("\n===========================================================")
    print("  [1/2] SCENARIUSZE BB84 (wiele prób)")
    print("===========================================================\n")

    scenario_summaries = {}

    for name, noise, eve in scenarios:
        print(f"Scenariusz: {name}")
        res = run_multiple_trials(
            n_trials=n_trials,
            n_bits=n_bits,
            noise_level=noise,
            eavesdropper=eve,
            threshold=threshold,
        )
        summary = res["summary"]
        scenario_summaries[name] = summary

        print(
            f"  Średni QBER:         {summary['mean_qber']:.2%} +/- {summary['std_qber']:.2%}"
        )
        print(
            f"  Średnia efektywność: {summary['mean_efficiency']:.2%} +/- {summary['std_efficiency']:.2%}"
        )
        print(
            f"  Średnia długość klucza: {summary['mean_key_length']:.1f} +/- {summary['std_key_length']:.1f}"
        )
        print(f"  Wskaźnik detekcji (secure=False): {summary['detection_rate']:.1%}\n")

    # Wykres QBER dla scenariuszy
    scenario_names = list(scenario_summaries.keys())
    qber_means = [scenario_summaries[s]["mean_qber"] for s in scenario_names]
    qber_stds = [scenario_summaries[s]["std_qber"] for s in scenario_names]

    plt.figure(figsize=(12, 7))
    plt.bar(
        scenario_names,
        qber_means,
        yerr=qber_stds,
        capsize=5,
        color=sns.color_palette("viridis", len(scenario_names)),
    )
    plt.axhline(
        y=threshold, color="r", linestyle="--", label=f"Próg QBER = {threshold:.0%}"
    )
    plt.xticks(rotation=45, ha="right")
    plt.ylabel("Średni QBER")
    plt.legend()
    plt.tight_layout()

    chart_path = os.path.join(output_dir, "bb84_qber_scenarios.png")
    plt.savefig(chart_path, dpi=300)
    plt.close()
    print(f"Zapisano wykres: {chart_path}")

    print("\n===========================================================")
    print("  [2/2] ANALIZA PRAWDOPODOBIEŃSTWA WYKRYCIA EWY")
    print("===========================================================\n")

    det_res = analyze_detection_probability(
        n_bits=500,
        sample_sizes=[10, 20, 30, 50, 72, 100],
        n_trials=100,
        threshold=threshold,
    )

    for n, rate, th in zip(
        det_res["sample_sizes"], det_res["detection_rates"], det_res["theoretical"]
    ):
        print(f"Sprawdzane bity: {n:3d} | wykryto: {rate:.1%} | teoria: {th:.1%}")

    # Wykres detekcji
    n_range = np.arange(1, 101)
    theoretical_curve = 1 - (3 / 4) ** n_range

    plt.figure(figsize=(10, 6))
    plt.plot(
        n_range, theoretical_curve, "b-", label="Teoretyczne 1 - (3/4)^n", linewidth=2
    )
    plt.plot(
        det_res["sample_sizes"],
        det_res["detection_rates"],
        "ro-",
        label="Symulacja",
        markersize=8,
    )
    plt.xlabel("Liczba sprawdzanych bitów")
    plt.ylabel("Prawdopodobieństwo wykrycia podsłuchu")
    # plt.title("Prawdopodobieństwo wykrycia Ewy w BB84")
    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.tight_layout()

    chart_path2 = os.path.join(output_dir, "bb84_detection_probability.png")
    plt.savefig(chart_path2, dpi=300)
    plt.close()
    print(f"Zapisano wykres: {chart_path2}")

    print(f"\n[INFO] Eksperyment 3 zakończony. Wyniki w folderze: {output_dir}")


def main():
    output_dir = "output_exp3"
    os.makedirs(output_dir, exist_ok=True)
    log_file = os.path.join(output_dir, "exp3_log.txt")

    original_stdout = sys.stdout
    dual_writer = DualWriter(log_file)
    sys.stdout = dual_writer

    try:
        print("===========================================================")
        print("  Eksperyment 3: Protokół BB84")
        print("===========================================================")

        run_experiment_3(output_dir)

    except Exception as e:
        print(f"\n[ERROR] Wystąpił błąd krytyczny: {e}")
        import traceback

        traceback.print_exc()

    finally:
        sys.stdout = original_stdout
        dual_writer.close()
        print(f"\n[INFO] Logi zapisano do: {log_file}")


if __name__ == "__main__":
    main()
