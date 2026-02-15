[![en](https://img.shields.io/badge/lang-en-red.svg)](README.md)

# Kryptografia w Erze Kwantowej

To repozytorium zawiera część eksperymentalną pracy magisterskiej zatytułowanej **"Kryptografia w Erze Kwantowej"**. Projekt demonstruje wpływ obliczeń kwantowych na współczesną kryptografię poprzez trzy kluczowe eksperymenty: symulację algorytmu Shora, benchmark algorytmów kryptografii postkwantowej (PQC) oraz symulację protokołu kwantowej dystrybucji klucza BB84.

## 📌 Wykorzystane Technologie

Projekt zaimplementowano w języku **Python 3.12.4**, z wykorzystaniem wirtualnego środowiska w celu izolacji zależności.

**Kluczowe biblioteki:**

- **Qiskit & Qiskit Aer**: Wykorzystywany do projektowania i symulacji obwodów kwantowych (algorytm Shora, BB84). Symulator Aer pozwala na modelowanie szumu i błędów kwantowych.
- **liboqs-python**: Wrapper (nakładka) dla `liboqs`, kluczowej biblioteki implementującej standardy NIST. Zapewnia dostęp do zoptymalizowanych implementacji ML-KEM, ML-DSA oraz SLH-DSA.
- **Cryptography**: Biblioteka służąca do realizacji testów porównawczych dla algorytmów klasycznych (RSA, ECDSA, AES-256 CBC) względem ich postkwantowych odpowiedników.
- **NumPy & Pandas**: Pakiety wykorzystywane do zbierania danych z pomiarów, ich agregacji oraz wyliczania statystyk opisowych.
- **Matplotlib & Seaborn**: Biblioteki dedykowane do generowania wykresów (histogramów, wykresów słupkowych), prezentujących rozkłady wyników wydajnościowych.

## 🚀 Instalacja i Konfiguracja

1.  **Sklonuj repozytorium:**

    ```bash
    git clone https://github.com/oksent-dev/kryptografia-w-erze-kwantowej.git
    cd kryptografia-w-erze-kwantowej
    ```

2.  **Utwórz i aktywuj środowisko wirtualne:**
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

3.  **Zainstaluj zależności:**
    ```bash
    pip install -r requirements.txt
    ```
    _Uwaga: Biblioteka `liboqs` musi być zainstalowana systemowo, aby `liboqs-python` działało poprawnie. Instrukcje znajdziesz na stronie [Open Quantum Safe](https://openquantumsafe.org/)._

## 🧪 Eksperymenty

### Eksperyment 1: Symulacja Algorytmu Shora

**Plik:** `exp1_shor.py`
Wykonuje symulację algorytmu Shora przy użyciu Qiskit dla faktoryzacji liczby N=15. Prezentuje przewagę kwantową w faktoryzacji liczb całkowitych, która stanowi zagrożenie dla kluczy RSA.

- **Kluczowe elementy:** Implementacja obwodów modularnego potęgowania, Kwantowa Estymacja Fazy (QPE), analiza ułamków łańcuchowych.
- **Wyniki:** `output_exp1/` (logi i histogramy).

### Eksperyment 2: Benchmark Kryptografii Postkwantowej

**Plik:** `exp2_pqc_benchmark.py`
Porównuje wydajność klasycznych algorytmów (RSA, ECDSA) z wybranymi przez NIST algorytmami postkwantowymi (ML-KEM, ML-DSA, SLH-DSA).

- **Metryki:** Czas generowania kluczy, czas enkapsulacji/podpisu, czas dekapsulacji/weryfikacji oraz rozmiary kluczy i podpisów.
- **Wyniki:** `output_exp2/` (wyniki CSV i wykresy porównawcze).

### Eksperyment 3: Kwantowa Dystrybucja Klucza (BB84)

**Plik:** `exp3_bb84.py`
Symuluje działanie protokołu BB84 dla bezpiecznej wymiany klucza (QKD). Demonstruje generowanie współdzielonego sekretu i wykrywanie podsłuchu (atak intercept-resend).

- **Kluczowe elementy:** Kodowanie/pomiar kubitów, proces uzgadniania baz (sifting), szacowanie stopy błędu kwantowego (QBER) oraz wzmocnienie prywatności.
- **Wyniki:** `output_exp3/` (logi, wykresy QBER i analiza prawdopodobieństwa detekcji).

## ▶️ Uruchamianie

Aby uruchomić wybrany eksperyment, wykonaj odpowiedni skrypt Pythona w aktywnym środowisku wirtualnym:

```bash
python exp1_shor.py

python exp2_pqc_benchmark.py

python exp3_bb84.py
```

## 👤 Autor

**Paweł Bielecki**
