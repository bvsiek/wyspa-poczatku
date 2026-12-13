# Wyspa Początku na silniku Tibia74-JS-Engine

To silnik Tibia74-JS-Engine (Forby) z podmienioną zawartością. Mapa to autorska wyspa startowa, a nie oryginalny świat CipSoftu. Grafiki pochodzą z paczek Shade'a z Ostępów. Potwory, spawny i NPC są nowe. Statystyki, ceny i awans postaci wziąłem z TibiaWiki.

## Wersja w przeglądarce (Netlify) - dla jednego gracza
Cały serwer gry działa w przeglądarce, w Web Workerze, więc nie potrzeba osobnego serwera. Netlify buduje tę wersję sam, według `netlify.toml`: polecenie `python3 narzedzia/build_web.py`, folder publikacji `web`.

- **Konta i postacie:** zapisują się w pamięci tej przeglądarki (localStorage). Autozapis działa co 15 s i przy chowaniu karty.
- **Domyślne konto:** 111111, hasło tibia. Własne konto założysz przyciskiem **Create Account**. Konto musi mieć min. 6 znaków, hasło też min. 6, a imię postaci składać się z liter.
- **Test lokalny:** uruchom `python3 narzedzia/build_web.py`, potem `cd web && python3 -m http.server 8090`, i otwórz http://127.0.0.1:8090/

Kod tej wersji jest w `web-src/`. `server-worker.js` uruchamia oryginalny serwer z `src/` i `data/` bez zmian w jego kodzie, a `offline.js` łączy z nim klienta.

## Uruchomienie z serwerem (macOS)

W Terminalu, w tym folderze:

    npm install
    python3 client-server.py    # okno 1: strona z klientem
    node login.js               # okno 2: serwer logowania
    node engine.js              # okno 3: serwer gry

Potem otwórz w przeglądarce http://127.0.0.1:8000/ i kliknij **Enter Game**. Domyślne konto to 111111, hasło tibia (postać God). Nowe konto założysz przyciskiem **Create Account**.

## Sterowanie dotykowe (telefon, tablet)
Najlepiej grać w poziomie. Na urządzeniu dotykowym po wejściu do gry pojawiają się:
- **Krzyżak (8 kierunków):** przytrzymaj kierunek, żeby iść.
- **Stuknięcie w mapę:** postać idzie w to miejsce.
- **Przytrzymanie palca (0,5 s) na mapie lub przedmiocie:** otwiera menu, jak prawy przycisk myszy.
- **Przeciąganie palcem:** przenosi przedmioty.
- **CEL:** atakuje najbliższego potwora. Kolejne stuknięcia przełączają na następnego.
- **STOP:** przerywa atak.
- **CZAT:** otwiera pole czatu z klawiaturą telefonu.

Na komputerze sterowanie dotykowe można włączyć do testów, dopisując `?dotyk` do adresu, np. http://127.0.0.1:8000/?dotyk.

## Dane z TibiaWiki
- **Potwory:** HP, doświadczenie, prędkość i maksymalne obrażenia pochodzą z tabel TibiaWiki (List of Creatures, Summoned Creature). Prędkość jest w obecnej skali Tibii. Wyjątek to rotworm: TibiaWiki nie podaje jego prędkości, więc wpisałem połowę wartości z 7.x, czyli 58. Loot pochodzi z danych 7.x (OTHire).

| Potwór | HP | Exp | Prędkość | Maks. obrażenia |
|---|---|---|---|---|
| Rat | 20 | 5 | 67 | 8 |
| Cave Rat | 30 | 10 | 75 | 10 |
| Rabbit | 15 | 0 | 90 | 0 |
| Deer | 25 | 0 | 98 | 1 |
| Snake | 15 | 10 | 60 | 9 |
| Spider | 20 | 12 | 76 | 9 |
| Bug | 29 | 18 | 80 | 23 |
| Wolf | 25 | 18 | 82 | 17 |
| Troll | 50 | 20 | 63 | 15 |
| Poison Spider | 26 | 22 | 80 | 22 |
| Bear | 80 | 23 | 78 | 25 |
| Orc | 70 | 25 | 75 | 35 |
| Skeleton | 50 | 35 | 77 | 30 |
| Rotworm | 65 | 40 | 58 | 40 |
| Minotaur | 100 | 50 | 84 | 45 |

- **Ceny w sklepach:**
  - Broń jest w cenach Obiego. Maczuga kosztuje 90.
  - Zbroje, tarcze i narzędzia są w cenach Lee'Delle. Studded armor kosztuje 90, a leather boots 10.
  - Jedzenie jest w cenach Williego: chleb 3, ser 5, mięso 5, szynka 8.
  - Wszystkie ceny są z TibiaWiki. Miecza i jabłek nie ma w sklepach, bo TibiaWiki nie potwierdziła ich ceny.
- **Awans postaci:** doświadczenie liczy wzór z TibiaWiki: 50/3 · (L³ − 6L² + 17L − 12). Poziom 8 to 4200 exp.
  - HP, mana i udźwig liczą się według profesji, np. knight ma HP = 15·L + 65.
  - Prędkość wynosi 109 + poziom, czyli 110 na poziomie 1.
  - Po awansie maksymalne HP, mana, udźwig i prędkość rosną od razu, a gra wyświetla komunikat o awansie.

## Co jest w grze
- **Mapa:** wyspa 160×140 z dwoma piętrami: powierzchnią i podziemiami. Na wyspie są wioska ze świątynią, las, góry z jaskinią trolli, bagno, krypta, kanały pod wioską, tunel z minotaurami i przystań.
- **Potwory i spawny:** 15 potworów i 66 spawnów, łącznie ok. 113 potworów. Zabite potwory odradzają się po czasie zapisanym w `data/740/spawns/definitions.json`.
- **NPC:** Każdy reaguje na `hi` / `witaj`.
  - Kapłanka Wiesława leczy na hasło `ulecz`, jeśli masz mniej niż 65 HP.
  - Kowal Bogdan, Zbrojmistrzyni Hela i Zielarka Jagna sprzedają towar. U nich wpisz `oferta` albo `trade`.
  - Skryba Lech i Kapitan Zbyszek tylko rozmawiają.
- **Komendy:**
  - `/waypoint <miejsce>` przenosi w wybrane miejsce. Miejsca: wioska, las, jaskinia-trolli, bagno, krypta, nora-szczurow, wyjscie-minotaury, przystan, krata-kanalu, kaplanka, kowal, zbrojmistrzyni, zielarka, skryba.
  - `/exp <ilość>` dodaje doświadczenie (do testów).
  - W tej wersji silnika komend może używać każdy gracz.

## Co zmieniłem w silniku
Poprawki są w `narzedzia/apply.py` i każda jest tam opisana:
- **Spawny:** dopisałem wczytywanie spawnów i odradzanie potworów. W wersji V1 ta funkcja była pusta.
- **Doświadczenie:** zabicie potwora psuło licznik doświadczenia, który zapisywał się jako pusty. Poprawiłem to i dopisałem awans postaci.
- **Potwory bez okrzyków:** wywracały serwer.
- **Kółka na mapie:** usunąłem debugowe kółka, które pathfinder rysował na mapie.
- **NPC:** nie słyszały graczy, nie mogły odpowiadać, a okno handlu się nie otwierało. Ich tekst był czarny i nieczytelny.

## Ograniczenia
- **Sprzedaż przedmiotów NPC:** w tej wersji silnika działa tylko kupowanie od NPC. Sprzedawania nie zaimplementował autor.
- **Klient a prędkość:** klient pokazuje na bieżąco tylko zmiany HP. Nowa mana i prędkość są liczone na serwerze, a w oknie statystyk widać je po ponownym zalogowaniu.
- **Tibia.dat:** plik `client/data/740/Tibia.dat` jest oryginalny. To tylko opis budowy obiektów, bez żadnej grafiki. Wszystkie grafiki są w nowym `Tibia.spr`.
- **Licencja silnika:** repozytorium silnika nie ma licencji. Zanim gdziekolwiek opublikujesz grę na tym kodzie, zapytaj autora.
- **Grafiki Shade'a:** przed publikacją sprawdź warunki ich licencji.

## Przebudowa (narzedzia/)
- `mapgen.py` + `render.py` tworzą mapę (`mapa.json`).
- `build_world.py` robi z mapy plik OTBM oraz potwory, spawny i NPC. Statystyki z TibiaWiki są w tabeli `WIKI`, a ceny na listach NPC.
- `build_sprites.py` buduje `Tibia.spr` z `sprites.png` Ostępów.
- `build_ui.py` tworzy grafiki interfejsu.
- `apply.py` instaluje wszystko w czystej kopii silnika.
