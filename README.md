# IMGW – Analiza hydrologiczna (GUI)

Aplikacja desktopowa w Pythonie do pobierania, przetwarzania i wizualizacji dobowych przepływów rzek na podstawie publicznych danych IMGW.

Program umożliwia analizę lat hydrologicznych dla wybranej stacji pomiarowej oraz porównanie przebiegów dobowych przepływu w jednym wykresie.

![Screenshot 1](img/screen.png)

## Funkcjonalności
* Automatyczne pobieranie danych hydrologicznych IMGW (dobowe przepływy)
* Obsługa wielu lat hydrologicznych jednocześnie
* Pobieranie i przetwarzanie danych w osobnym wątku (GUI nie zawiesza się)
* Wizualizacja oparta o Matplotlib + Qt
* Prosty interfejs graficzny (PySide6)

## Dzialanie
### Użytkownik wybiera:
* rok początkowy
* rok końcowy
* numer stacji IMGW

### Program:
* pobiera miesięczne archiwa ZIP z serwera IMGW
* rozpakowuje pliki CSV
* filtruje dane dla wybranej stacji
* scala dane w jedną serię czasową

### Dane są rysowane jako:
* przepływy dobowe (Q) w funkcji numeru dnia roku hydrologicznego
* osobna krzywa dla każdego roku
* zaznaczone minimum i maksimum

### Źródła
Dane pochodzą z publicznego repozytorium IMGW: https://danepubliczne.imgw.pl/

## Uruchomienie
Do poprawnego działania zainstalowany musi byc interpreter python w wersji co najmniej 3.9, a także dodatkowe moduły:
```
pip install pandas requests matplotlib PySide6 numpy
```
Aby uruchomic program należy wywołac polecenie:
```
python3 main.py
```
