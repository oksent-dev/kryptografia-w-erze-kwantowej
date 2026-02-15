# ============================================================
#  Eksperyment 2: Benchmark algorytmów postkwantowych (PQC)
#  vs klasyczne standardy (RSA, ECDSA, AES)
# ============================================================

import os
import sys
import random
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import oqs

from cryptography.hazmat.primitives.asymmetric import rsa, ec, padding
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes


from utils import DualWriter, measure_time

# ------------------------------------------------------------
# 1. Konfiguracja i funkcje pomocnicze
# ------------------------------------------------------------

RANDOM_SEED = 42
random.seed(RANDOM_SEED)
np.random.seed(RANDOM_SEED)

# Liczba iteracji dla benchmarków
KEM_ITERATIONS = 50
SIG_ITERATIONS = 50
AES_ITERATIONS = 100


# ------------------------------------------------------------
# 2. Benchmark KEM: ML-KEM vs RSA
# ------------------------------------------------------------


def benchmark_kem_pqc(algorithm_name, iterations=KEM_ITERATIONS):
    """
    Benchmark PQC KEM (ML-KEM) z użyciem liboqs.
    """
    results = {
        "algorithm": algorithm_name,
        "type": "PQC-KEM",
    }

    with oqs.KeyEncapsulation(algorithm_name) as kem:
        # 1. Generowanie kluczy
        def keygen():
            _ = kem.generate_keypair()

        stats = measure_time(keygen, iterations=iterations)
        results["keygen_mean_ms"] = stats["mean"] * 1000.0

        # Klucze do testu encap/decap
        public_key = kem.generate_keypair()

        # Pobranie secret key
        if hasattr(kem, "export_secret_key"):
            sk = kem.export_secret_key()
        else:
            sk = b""  # Fallback, niepowinno się zdarzyć

        # 2. Enkapsulacja
        def encaps():
            ct, ss = kem.encap_secret(public_key)
            return ct, ss

        stats = measure_time(encaps, iterations=iterations)
        results["encap_mean_ms"] = stats["mean"] * 1000.0

        ct_sample, ss_sample = kem.encap_secret(public_key)

        # 3. Dekapsulacja
        def decaps():
            _ = kem.decap_secret(ct_sample)

        stats = measure_time(decaps, iterations=iterations)
        results["decap_mean_ms"] = stats["mean"] * 1000.0

        # 4. Rozmiary
        results["public_key_bytes"] = len(public_key)
        results["secret_key_bytes"] = len(sk)
        results["ciphertext_bytes"] = len(ct_sample)
        results["shared_secret_bytes"] = len(ss_sample)

    return results


def benchmark_kem_rsa(key_size=2048, iterations=KEM_ITERATIONS):
    """
    Benchmark RSA jako KEM (szyfrowanie losowego klucza).
    """
    results = {
        "algorithm": f"RSA-{key_size}",
        "type": "Classical-KEM",
    }

    # 1. Generowanie kluczy
    def keygen():
        _ = rsa.generate_private_key(
            public_exponent=65537,
            key_size=key_size,
        )

    stats = measure_time(keygen, iterations=iterations)
    results["keygen_mean_ms"] = stats["mean"] * 1000.0

    # Klucze
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=key_size,
    )
    public_key = private_key.public_key()

    # Symulacja Shared Secret
    secret_message = os.urandom(32)

    # 2. Enkapsulacja
    def encrypt():
        _ = public_key.encrypt(
            secret_message,
            padding.OAEP(
                mgf=padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None,
            ),
        )

    stats = measure_time(encrypt, iterations=iterations)
    results["encap_mean_ms"] = stats["mean"] * 1000.0

    ciphertext = public_key.encrypt(
        secret_message,
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None,
        ),
    )

    # 3. Dekapsulacja
    def decrypt():
        _ = private_key.decrypt(
            ciphertext,
            padding.OAEP(
                mgf=padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None,
            ),
        )

    stats = measure_time(decrypt, iterations=iterations)
    results["decap_mean_ms"] = stats["mean"] * 1000.0

    # 4. Rozmiary
    pub_pem = public_key.public_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    priv_pem = private_key.private_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )

    results["public_key_bytes"] = len(pub_pem)
    results["secret_key_bytes"] = len(priv_pem)
    results["ciphertext_bytes"] = len(ciphertext)
    results["shared_secret_bytes"] = len(secret_message)

    return results


# ------------------------------------------------------------
# 3. Benchmark Podpisów: ML-DSA vs RSA/ECDSA
# ------------------------------------------------------------


def benchmark_sig_pqc(algorithm_name, iterations=SIG_ITERATIONS):
    """
    Benchmark PQC Signature (ML-DSA, SLH-DSA).
    """
    results = {
        "algorithm": algorithm_name,
        "type": "PQC-Signature",
    }

    message = b"Benchmark PQC Signature Message"

    with oqs.Signature(algorithm_name) as sig:
        # 1. Keygen
        def keygen():
            _ = sig.generate_keypair()

        stats = measure_time(keygen, iterations=iterations)
        results["keygen_mean_ms"] = stats["mean"] * 1000.0

        public_key = sig.generate_keypair()
        if hasattr(sig, "export_secret_key"):
            sk = sig.export_secret_key()
        else:
            sk = b""

        # 2. Sign
        def sign():
            _ = sig.sign(message)

        stats = measure_time(sign, iterations=iterations)
        results["sign_mean_ms"] = stats["mean"] * 1000.0

        signature = sig.sign(message)

        # 3. Verify
        def verify():
            _ = sig.verify(message, signature, public_key)

        stats = measure_time(verify, iterations=iterations)
        results["verify_mean_ms"] = stats["mean"] * 1000.0

        # 4. Rozmiary
        results["public_key_bytes"] = len(public_key)
        results["secret_key_bytes"] = len(sk)
        results["signature_bytes"] = len(signature)

    return results


def benchmark_sig_rsa(key_size=2048, iterations=SIG_ITERATIONS):
    """Benchmark RSA Signature."""
    results = {
        "algorithm": f"RSA-{key_size}",
        "type": "Classical-Signature",
    }

    message = b"Benchmark RSA Signature Message"

    def keygen():
        _ = rsa.generate_private_key(
            public_exponent=65537,
            key_size=key_size,
        )

    stats = measure_time(keygen, iterations=iterations)
    results["keygen_mean_ms"] = stats["mean"] * 1000.0

    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=key_size,
    )
    public_key = private_key.public_key()

    def sign():
        _ = private_key.sign(
            message,
            padding.PSS(
                mgf=padding.MGF1(hashes.SHA256()),
                salt_length=padding.PSS.MAX_LENGTH,
            ),
            hashes.SHA256(),
        )

    stats = measure_time(sign, iterations=iterations)
    results["sign_mean_ms"] = stats["mean"] * 1000.0

    signature = private_key.sign(
        message,
        padding.PSS(
            mgf=padding.MGF1(hashes.SHA256()),
            salt_length=padding.PSS.MAX_LENGTH,
        ),
        hashes.SHA256(),
    )

    def verify():
        public_key.verify(
            signature,
            message,
            padding.PSS(
                mgf=padding.MGF1(hashes.SHA256()),
                salt_length=padding.PSS.MAX_LENGTH,
            ),
            hashes.SHA256(),
        )

    stats = measure_time(verify, iterations=iterations)
    results["verify_mean_ms"] = stats["mean"] * 1000.0

    pub_der = public_key.public_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    priv_der = private_key.private_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )

    results["public_key_bytes"] = len(pub_der)
    results["secret_key_bytes"] = len(priv_der)
    results["signature_bytes"] = len(signature)

    return results


def benchmark_sig_ecdsa(curve_name="secp256r1", iterations=SIG_ITERATIONS):
    """Benchmark ECDSA."""
    if curve_name == "secp256r1":
        curve_obj = ec.SECP256R1()
    elif curve_name == "secp384r1":
        curve_obj = ec.SECP384R1()
    else:
        raise ValueError("Unknown curve")

    results = {
        "algorithm": f"ECDSA-{curve_name}",
        "type": "Classical-Signature",
    }

    message = b"Benchmark ECDSA Message"

    def keygen():
        _ = ec.generate_private_key(curve_obj)

    stats = measure_time(keygen, iterations=iterations)
    results["keygen_mean_ms"] = stats["mean"] * 1000.0

    private_key = ec.generate_private_key(curve_obj)
    public_key = private_key.public_key()

    def sign():
        _ = private_key.sign(message, ec.ECDSA(hashes.SHA256()))

    stats = measure_time(sign, iterations=iterations)
    results["sign_mean_ms"] = stats["mean"] * 1000.0

    signature = private_key.sign(message, ec.ECDSA(hashes.SHA256()))

    def verify():
        public_key.verify(signature, message, ec.ECDSA(hashes.SHA256()))

    stats = measure_time(verify, iterations=iterations)
    results["verify_mean_ms"] = stats["mean"] * 1000.0

    pub_der = public_key.public_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    priv_der = private_key.private_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )

    results["public_key_bytes"] = len(pub_der)
    results["secret_key_bytes"] = len(priv_der)
    results["signature_bytes"] = len(signature)

    return results


# ------------------------------------------------------------
# 4. Benchmark AES (symetryczny, dla porównania)
# ------------------------------------------------------------


def benchmark_aes(key_size_bits=128, iterations=AES_ITERATIONS):
    """Benchmark AES CBC."""
    data_size = 1024 * 1024  # 1 MB
    results = {
        "algorithm": f"AES-{key_size_bits}",
        "type": "Symmetric",
    }

    key = os.urandom(key_size_bits // 8)
    iv = os.urandom(16)
    plaintext = os.urandom(data_size)

    def encrypt():
        cipher = Cipher(algorithms.AES(key), modes.CBC(iv))
        encryptor = cipher.encryptor()
        _ = encryptor.update(plaintext) + encryptor.finalize()

    stats = measure_time(encrypt, iterations=iterations)
    results["enc_mean_ms"] = stats["mean"] * 1000.0

    # Ciphertext
    cipher = Cipher(algorithms.AES(key), modes.CBC(iv))
    encryptor = cipher.encryptor()
    ciphertext = encryptor.update(plaintext) + encryptor.finalize()

    def decrypt():
        cipher = Cipher(algorithms.AES(key), modes.CBC(iv))
        decryptor = cipher.decryptor()
        _ = decryptor.update(ciphertext) + decryptor.finalize()

    stats = measure_time(decrypt, iterations=iterations)
    results["dec_mean_ms"] = stats["mean"] * 1000.0

    # Przepustowość
    throughput = (data_size / (results["enc_mean_ms"] / 1000.0)) / (1024 * 1024)
    results["throughput_MBps"] = throughput
    results["data_size_bytes"] = data_size

    return results


# ------------------------------------------------------------
# 5. Wizualizacje
# ------------------------------------------------------------


def create_plots(kem_df, sig_df, aes_df, output_dir):
    """Generuje wykresy porównawcze."""
    sns.set_theme(style="whitegrid", context="talk")

    # Pomocnicza funkcja do rysowania
    def save_plot(data, x, y, hue, filename, ylabel):
        plt.figure(figsize=(12, 7))
        sns.barplot(data=data, x=x, y=y, hue=hue, palette="viridis")
        # Tytuł usunięty (będzie w opisie w pracy)
        plt.ylabel(ylabel)
        plt.xlabel("")
        plt.xticks(rotation=45, ha="right")
        plt.legend(title="Typ")
        plt.tight_layout()
        path = os.path.join(output_dir, filename)
        plt.savefig(path, dpi=300)
        plt.close()

    # --- KEM ---
    if not kem_df.empty:
        save_plot(
            kem_df,
            "algorithm",
            "keygen_mean_ms",
            "type",
            "kem_keygen_time.png",
            "Czas (ms)",
        )
        save_plot(
            kem_df,
            "algorithm",
            "encap_mean_ms",
            "type",
            "kem_encap_time.png",
            "Czas (ms)",
        )
        save_plot(
            kem_df,
            "algorithm",
            "decap_mean_ms",
            "type",
            "kem_decap_time.png",
            "Czas (ms)",
        )
        save_plot(
            kem_df,
            "algorithm",
            "public_key_bytes",
            "type",
            "kem_pubkey_size.png",
            "Rozmiar (bajty)",
        )

    # --- SIGNATURE ---
    if not sig_df.empty:
        save_plot(
            sig_df,
            "algorithm",
            "keygen_mean_ms",
            "type",
            "sig_keygen_time.png",
            "Czas (ms)",
        )
        save_plot(
            sig_df,
            "algorithm",
            "sign_mean_ms",
            "type",
            "sig_sign_time.png",
            "Czas (ms)",
        )
        save_plot(
            sig_df,
            "algorithm",
            "verify_mean_ms",
            "type",
            "sig_verify_time.png",
            "Czas (ms)",
        )
        save_plot(
            sig_df,
            "algorithm",
            "signature_bytes",
            "type",
            "sig_signature_size.png",
            "Rozmiar (bajty)",
        )

    # --- AES ---
    if not aes_df.empty:
        save_plot(
            aes_df,
            "algorithm",
            "throughput_MBps",
            "type",
            "aes_throughput.png",
            "Przepustowość (MB/s)",
        )


# ------------------------------------------------------------
# 6. Główna funkcja eksperymentu
# ------------------------------------------------------------


def run_experiment_2():
    output_dir = "output_exp2"
    os.makedirs(output_dir, exist_ok=True)

    # Zbiory danych wynikowych
    kem_results = []
    sig_results = []
    aes_results = []

    # --- 1. KEM ---
    print("\n[1/3] Rozpoczynanie benchmarku KEM (ML-KEM vs RSA)...")

    # PQC
    pqc_kems = ["ML-KEM-512", "ML-KEM-768", "ML-KEM-1024"]
    for name in pqc_kems:
        print(f"  -> Testowanie PQC: {name}")
        res = benchmark_kem_pqc(name)
        if res:
            kem_results.append(res)

    # Classical
    rsa_sizes = [2048, 4096]
    for size in rsa_sizes:
        print(f"  -> Testowanie Classical: RSA-{size}")
        kem_results.append(benchmark_kem_rsa(size))

    pd.DataFrame(kem_results).to_csv(
        os.path.join(output_dir, "results_kem.csv"), index=False
    )

    # --- 2. SIGNATURE ---
    print("\n[2/3] Rozpoczynanie benchmarku Podpisów (ML-DSA vs RSA/ECDSA)...")

    # PQC
    pqc_sigs = ["ML-DSA-44", "ML-DSA-65", "SPHINCS+-SHA2-128s-simple"]
    for name in pqc_sigs:
        print(f"  -> Testowanie PQC: {name}")
        res = benchmark_sig_pqc(name)
        if res:
            sig_results.append(res)

    # Classical
    print("  -> Testowanie Classical: RSA-2048")
    sig_results.append(benchmark_sig_rsa(2048))
    print("  -> Testowanie Classical: ECDSA-P256")
    sig_results.append(benchmark_sig_ecdsa("secp256r1"))

    pd.DataFrame(sig_results).to_csv(
        os.path.join(output_dir, "results_sig.csv"), index=False
    )

    # --- 3. AES ---
    print("\n[3/3] Rozpoczynanie benchmarku AES...")
    aes_results.append(benchmark_aes(128))
    aes_results.append(benchmark_aes(256))
    pd.DataFrame(aes_results).to_csv(
        os.path.join(output_dir, "results_aes.csv"), index=False
    )

    # --- 4. Wykresy ---
    print("\n[4/4] Generowanie wykresów...")
    create_plots(
        pd.DataFrame(kem_results),
        pd.DataFrame(sig_results),
        pd.DataFrame(aes_results),
        output_dir,
    )

    print(f"\n[INFO] Zakończono eksperyment 2. Wyniki zapisano w '{output_dir}'.")


if __name__ == "__main__":
    # Konfiguracja logowania do pliku i konsoli
    output_dir = "output_exp2"
    os.makedirs(output_dir, exist_ok=True)
    log_file = os.path.join(output_dir, "exp2_log.txt")

    original_stdout = sys.stdout
    dual_writer = DualWriter(log_file)
    sys.stdout = dual_writer

    try:
        print("===========================================================")
        print("  Eksperyment 2: Kryptografia Postkwantowa (Benchmark)")
        print("===========================================================")

        run_experiment_2()

    except Exception as e:
        print(f"\n[ERROR] Wystąpił krytyczny błąd: {e}")
        import traceback

        traceback.print_exc()
    finally:
        sys.stdout = original_stdout
        dual_writer.close()
