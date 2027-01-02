# FossBot — sterowanie z detekcją skupienia operatora (ROS 2 Jazzy)

Projekt interfejsu sterowania robotem mobilnym **FossBot** w ROS 2 Jazzy. Robot jest sterowany strzałkami klawiatury w oknie GUI, a dodatkowy node wizyjny sprawdza za pomocą kamery, czy operator patrzy na ekran — jeśli odwróci wzrok lub zniknie z kadru, robot automatycznie zatrzymuje się i blokuje jazdę.

## Struktura projektu (`src/`)

- **`fossbot_arrow_control`** (`arrow_control`) — okno PyQt5 do sterowania robotem strzałkami (`↑`, `↓`, `←`, `→`). Publikuje komendy `geometry_msgs/msg/Twist` na `/cmd_vel`, ale tylko wtedy, gdy `/face_focus/focused` ma wartość `true`.
- **`fossbot_face_focus`** (`face_focus`) — node oparty o MediaPipe `FaceLandmarker` i OpenCV, który analizuje obraz z kamery i publikuje stan skupienia operatora:
  - `/face_focus/state` (`std_msgs/String`): `focused`, `away` lub `no_face`,
  - `/face_focus/focused` (`std_msgs/Bool`): `true` wyłącznie dla stanu `focused`.
- **`fossbot_telemetry`** (`telemetry`) — live plot prędkości liniowej (`v`) i kątowej (`ω`) robota z `/odom` z tłem wykresu kolorowanym na zielono, gdy operator jest `focused`, oraz na czerwono, gdy nie patrzy na ekran (`/face_focus/focused`).
- **`fossbot_educational_description`**, **`fossbot_educational_sim_hw`** — model, światy i symulacja FOSSBota w Gazebo Harmonic.

## Wymagania i instalacja (RoboStack + Pixi)

Środowisko działa natywnie na **macOS** i **Linux** dzięki RoboStack + Pixi (bez Dockera i noVNC). Zbudowane paczki trafiają do katalogu `.pixi-ws/`.

```bash
# 1. Instalacja Pixi (macOS)
brew install pixi
# Na Linux: curl -fsSL https://pixi.sh/install.sh | bash

# 2. Pobranie środowiska ROS 2 Jazzy z pixi.lock
pixi install

# 3. Zbudowanie pakietów ROS 2 z katalogu src/
pixi run build
```

> Na macOS terminal musi mieć uprawnienia do kamery: *Ustawienia systemowe → Prywatność i ochrona → Kamera*.

## Uruchomienie projektu

Otwórz trzy osobne karty terminala w katalogu repozytorium i uruchom:

1. **Symulacja FOSSBota (Gazebo + RViz2):**
   ```bash
   pixi run sim
   ```
2. **Detekcja skupienia z kamery:**
   ```bash
   pixi run face-focus
   ```
   Po starcie spójrz na środek ekranu i naciśnij `C` w oknie podglądu, aby skalibrować środek patrzenia.
3. **Sterowanie strzałkami:**
   ```bash
   pixi run arrow_control
   ```
   Gdy okno ma fokus i `face_focus` raportuje `focused`, strzałki poruszają robotem. Po odwróceniu wzroku robot zatrzymuje się automatycznie.
4. **Telemetria prędkości na żywo (opcjonalnie w 4. karcie):**
   ```bash
   pixi run telemetry
   ```
   Wyświetla wykres prędkości liniowej i kątowej robota z zielonym tłem dla fragmentów `focused` i czerwonym dla `not focused`.

## Parametry własnych nodów

### `fossbot_arrow_control` (`arrow_control`)

| Parametr | Domyślnie | Opis |
|---|---|---|
| `linear_speed` | `0.2` | Prędkość liniowa [m/s] |
| `angular_speed` | `1.0` | Prędkość kątowa [rad/s] |

Przykład uruchomienia z własnymi parametrami:
```bash
pixi run arrow_control --ros-args -p linear_speed:=0.4 -p angular_speed:=1.5
```

### `fossbot_face_focus` (`face_focus`)

| Parametr | Domyślnie | Opis |
|---|---|---|
| `camera` | `0` | Indeks kamery w systemie |
| `preview` | `true` | Wyświetlanie okna z podglądem |
| `max_yaw`, `max_pitch` | `20.0`, `15.0` | Dozwolone odchylenie wzroku od środka ekranu [°] |
| `center_yaw`, `center_pitch` | `0.0`, `-10.0` | Kierunek środka ekranu względem kamery [°] |
| `eye_range` | `30.0` | Kąt odpowiadający pełnemu wychyleniu oczu [°] |
| `hold_time` | `0.5` | Czas [s], po którym zmienia się stan |

Wartości wypisane po kalibracji klawiszem `C` można podać przy kolejnym uruchomieniu:
```bash
pixi run face-focus --ros-args -p center_yaw:=1.5 -p center_pitch:=-12.0
```

### `fossbot_telemetry` (`telemetry`)

| Parametr | Domyślnie | Opis |
|---|---|---|
| `odom_topic` | `/odom` | Topic odometrii robota (`nav_msgs/msg/Odometry`) |
| `focus_topic` | `/face_focus/focused` | Topic skupienia operatora (`std_msgs/msg/Bool`) |
| `window_sec` | `30.0` | Długość przesuwnego okna wykresu [s] |
| `update_hz` | `15.0` | Częstotliwość odświeżania wykresu [Hz] |

## Przydatne komendy Pixi

Możesz pracować albo bezpośrednio w shellu ROS 2 (`pixi shell` automatycznie ładuje środowisko i `.pixi-ws/install` przez `scripts/pixi_activate.sh`), albo korzystać ze skrótów `pixi run`:

| Komenda | Opis |
|---|---|
| `pixi run build` | Buduje paczki z `src/` do `.pixi-ws/` (`--symlink-install`) |
| `pixi run clean-ws` | Usuwa `.pixi-ws/` (czysty rebuild) |
| `pixi run sim` | Symulacja FOSSBota (`simple_shapes.sdf`) + RViz2 |
| `pixi run sim-no-rviz` | Symulacja bez RViz2 |
| `pixi run face-focus` | Uruchamia node `face_focus` |
| `pixi run arrow_control` | Uruchamia node `arrow_control` |
| `pixi run telemetry` | Uruchamia wykres telemetrii prędkości na żywo |
| `pixi run teleop` | Standardowe sterowanie z klawiatury (`teleop_twist_keyboard`) |
| `pixi run rviz` | Otwiera natywne okno `rviz2` |
| `pixi run foxglove` | Mostek WebSocket dla Foxglove Studio (`ws://localhost:8765`) |
| `pixi run nodes` | Lista aktywnych nodów (`ros2 node list`) |
| `pixi run topics` | Lista aktywnych topiców (`ros2 topic list`) |
| `pixi run pkgs` | Lista dostępnych paczek (`ros2 pkg list`) |

### Development

- Dzięki `--symlink-install` edycja istniejących plików `.py` działa od razu bez ponownego budowania.
- `pixi run build` trzeba uruchomić ponownie po dodaniu nowej paczki, nowego punktu wejścia w `setup.py` lub nowych plików launch/config/URDF (a następnie otworzyć nowy `pixi shell`).
- Robot utrzymuje ostatnią komendę `/cmd_vel` — w razie potrzeby zatrzymasz go ręcznie:
  ```bash
  ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.0}, angular: {z: 0.0}}"
  ```

## Podłączenie do fizycznego FOSSBota (sieć laboratoryjna)

Domyślnie `pixi.toml` ustawia `ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST`, aby nie mieszać topiców w sieci pracowni. Aby połączyć się z prawdziwym robotem, nadpisz zmienne przy starcie shella (zastępując `1` numerem `ROS_DOMAIN_ID` robota):

```bash
ROS_DOMAIN_ID=1 ROS_AUTOMATIC_DISCOVERY_RANGE=SUBNET pixi shell
ros2 topic list
```

## Opcjonalny podgląd w Foxglove Studio

```bash
pixi run foxglove
```
Następnie w [app.foxglove.dev](https://app.foxglove.dev) wybierz *Open connection → Foxglove WebSocket* i połącz się z `ws://localhost:8765`.

## Rozwiązywanie problemów

- **Nowa paczka nie pojawia się w `ros2 pkg list`:** uruchom `pixi run build` i otwórz nowy `pixi shell`.
- **`ros2 node list` / `ros2 topic list` pokazuje stare wpisy:** zrestartuj demona przez `ros2 daemon stop && ros2 daemon start`.
- **Zduplikowane procesy symulacji:** zamknij je przez `pkill -f "ros2 launch"`.
