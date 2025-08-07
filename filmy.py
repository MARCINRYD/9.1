import pandas as pd
import matplotlib.pyplot as plt
import ast
import os
import glob
import tkinter as tk
from tkinter import filedialog
import sys
import numpy as np

def find_csv_files():
    """Znajduje pliki CSV na pulpicie i w folderze Dokumenty"""
    search_paths = [
        os.path.join(os.path.expanduser('~'), 'Desktop'),
        os.path.join(os.path.expanduser('~'), 'Documents'),
        os.path.join(os.path.expanduser('~'), 'Downloads')
    ]
    
    csv_files = []
    for path in search_paths:
        csv_files.extend(glob.glob(os.path.join(path, '**', '*.csv'), recursive=True))
    
    return csv_files

def select_file_via_dialog(title):
    """Wyświetla dialog do wyboru pliku"""
    root = tk.Tk()
    root.withdraw()
    file_path = filedialog.askopenfilename(
        title=title,
        filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
    )
    return file_path

# Próba automatycznego znalezienia plików
print("Szukam plików CSV na pulpicie i w folderach użytkownika...")
csv_files = find_csv_files()

movies_path = next((f for f in csv_files if 'movie' in os.path.basename(f).lower()), None)
genres_path = next((f for f in csv_files if 'genre' in os.path.basename(f).lower()), None)

# Jeśli nie znaleziono, użyj dialogu
if not movies_path:
    print("Nie znaleziono pliku movies.csv automatycznie.")
    movies_path = select_file_via_dialog("Wybierz plik movies.csv")
if not genres_path:
    print("Nie znaleziono pliku genres.csv automatycznie.")
    genres_path = select_file_via_dialog("Wybierz plik genres.csv")

# Sprawdzenie czy pliki istnieją
if not movies_path or not os.path.exists(movies_path):
    print(f"BŁĄD: Plik movies.csv nie istnieje! ({movies_path})")
    sys.exit(1)
if not genres_path or not os.path.exists(genres_path):
    print(f"BŁĄD: Plik genres.csv nie istnieje! ({genres_path})")
    sys.exit(1)

print(f"Wczytywanie movies.csv z: {movies_path}")
print(f"Wczytywanie genres.csv z: {genres_path}")

# Wczytywanie danych z dodatkowymi zabezpieczeniami
try:
    movies = pd.read_csv(movies_path)
    genres = pd.read_csv(genres_path)
except Exception as e:
    print(f"Błąd podczas wczytywania plików: {e}")
    sys.exit(1)

# Poprawka: Analiza struktury pliku z gatunkami
print("\nStruktura pliku genres.csv:")
print(genres.head())
print("\nKolumny w genres.csv:", genres.columns.tolist())

# Poprawka: Dostosowanie kolumn w pliku z gatunkami
# Jeśli plik ma kolumnę 'genres', zmień nazwę na 'name'
if 'genres' in genres.columns:
    genres = genres.rename(columns={'genres': 'name'})

# Jeśli plik ma kolumnę bez nazwy z ID, zmień nazwę na 'id'
if '' in genres.columns or genres.columns[0] == 'Unnamed: 0':
    genres = genres.rename(columns={genres.columns[0]: 'id'})

# Zadanie 1: 10 najwyżej ocenianych filmów
try:
    vote_count_q3 = movies['vote_count'].quantile(0.75)
    top_movies = movies[movies['vote_count'] > vote_count_q3] \
        .nlargest(10, 'vote_average')[['title', 'vote_average', 'vote_count']]
    print("\nZadanie 1: 10 najwyżej ocenianych filmów")
    print(top_movies.to_string(index=False))
except KeyError as e:
    print(f"Brak wymaganej kolumny w danych: {e}")
    top_movies = pd.DataFrame(columns=['title', 'vote_average', 'vote_count'])

# Zadanie 2: Wykres średniego przychodu i budżetu (2010-2016)
try:
    # Sprawdź czy istnieje kolumna z datą
    if 'release_date' not in movies.columns:
        raise KeyError("Brak kolumny 'release_date'")
    
    # Konwersja daty
    movies['release_date'] = pd.to_datetime(movies['release_date'], errors='coerce')
    movies['year'] = movies['release_date'].dt.year
    
    # Filtracja i obliczenia
    filtered = movies[(movies['year'] >= 2010) & (movies['year'] <= 2016)]
    
    grouped = filtered.groupby('year').agg(
        avg_revenue=('revenue', 'mean'),
        avg_budget=('budget', 'mean')
    ).reset_index()
    
    # Konwersja na miliony
    grouped['avg_revenue'] /= 1e6
    grouped['avg_budget'] /= 1e6
    
    # Tworzenie wykresu
    fig, ax = plt.subplots(figsize=(12, 6))
    bars = ax.bar(grouped['year'], grouped['avg_revenue'], color='skyblue', label='Średni przychód')
    line = ax.plot(grouped['year'], grouped['avg_budget'], 'ro-', linewidth=2, markersize=8, label='Średni budżet')
    
    # Formatowanie wykresu
    ax.set_title('Średni przychód i budżet filmu w latach 2010-2016 roku', fontsize=14)
    ax.set_xlabel('Rok', fontsize=12)
    ax.set_ylabel('Miliony USD', fontsize=12)
    ax.set_xticks(grouped['year'])
    ax.legend(loc='upper left', bbox_to_anchor=(1, 1))
    ax.grid(axis='y', linestyle='--', alpha=0.7)
    
    # Zapis wykresu
    output_path = os.path.join(os.path.expanduser('~'), 'Desktop', 'wykres_zad2.png')
    plt.tight_layout()
    plt.savefig(output_path)
    plt.close()
    print(f"\nWykres zapisano w: {output_path}")
    
except Exception as e:
    print(f"\nBłąd podczas tworzenia wykresu: {e}")

# Zadanie 3: Połączenie baz filmów i gatunków
most_common_genre = "Nieznany"
count_common = 0
longest_genre = "Nieznany"
avg_duration = 0

try:
    # Poprawka: Sprawdzenie struktury kolumn gatunków
    print("\nStruktura pliku genres.csv po poprawkach:")
    print(genres.head())
    
    # Poprawka: Jeśli nie ma kolumny 'id', użyj pierwszej kolumny
    if 'id' not in genres.columns and len(genres.columns) > 0:
        genres = genres.rename(columns={genres.columns[0]: 'id'})
    if 'name' not in genres.columns and len(genres.columns) > 1:
        genres = genres.rename(columns={genres.columns[1]: 'name'})
    
    # Sprawdź czy kolumna z gatunkami istnieje w movies
    genre_col = next((col for col in movies.columns if 'genre' in col.lower()), None)
    if not genre_col:
        raise KeyError("Nie znaleziono kolumny z gatunkami w movies.csv")
    
    # Konwersja genre_ids - uproszczona wersja
    movies['genre_ids'] = movies[genre_col].astype(str).str.split(',')
    
    # Rozbicie i połączenie
    movies_exp = movies.explode('genre_ids')
    movies_exp['genre_ids'] = pd.to_numeric(movies_exp['genre_ids'], errors='coerce')
    merged = pd.merge(movies_exp, genres, left_on='genre_ids', right_on='id', how='left')
    merged['genre_name'] = merged['name'].fillna('Nieznany')
    
    # Zadanie 4: Najczęstszy gatunek
    genre_counts = merged['genre_name'].value_counts()
    most_common_genre = genre_counts.idxmax()
    count_common = genre_counts.max()
    
    # Zadanie 5: Gatunek z najdłuższym czasem trwania
    runtime_filtered = merged[merged['runtime'].notna() & (merged['runtime'] > 0)]
    avg_runtime = runtime_filtered.groupby('genre_name')['runtime'].mean()
    longest_genre = avg_runtime.idxmax()
    avg_duration = avg_runtime.max()
    
    # Zadanie 6: Histogram
    longest_genre_movies = merged[merged['genre_name'] == longest_genre]
    plt.figure(figsize=(10, 6))
    plt.hist(longest_genre_movies['runtime'].dropna(), bins=20, color='skyblue', edgecolor='black')
    plt.title(f'Histogram czasu trwania filmów: {longest_genre}')
    plt.xlabel('Czas trwania (minuty)')
    plt.ylabel('Liczba filmów')
    plt.grid(axis='y', alpha=0.75)
    
    # Zapis histogramu
    hist_path = os.path.join(os.path.expanduser('~'), 'Desktop', 'histogram_zad6.png')
    plt.savefig(hist_path)
    plt.close()
    print(f"Histogram zapisano w: {hist_path}")
    
except Exception as e:
    import traceback
    print(f"Błąd podczas przetwarzania gatunków: {str(e)}")
    print(f"Szczegóły błędu:\n{traceback.format_exc()}")

# Prezentacja wyników
print("\n" + "="*50)
print("Zadanie 4:")
print(f"Najczęstszy gatunek: {most_common_genre}, Liczba filmów: {count_common}")

print("\n" + "="*50)
print("Zadanie 5:")
print(f"Gatunek z najdłuższym średnim czasem: {longest_genre} ({avg_duration:.1f} minut)")
print("="*50)