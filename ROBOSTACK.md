# ROS 2 Jazzy natywnie przez RoboStack + Pixi (Mac / Linux)

Natywne środowisko ROS 2 Jazzy (bez Dockera i bez wirtualnego pulpitu noVNC). Okna GUI (`rviz2`, `rqt`, Gazebo) otwierają się bezpośrednio na Twoim systemie, a kod edytujesz normalnie w lokalnym IDE.

Build z Pixi trafia do osobnego katalogu `.pixi-ws/`, więc **nie psuje** ewentualnego środowiska z Dockera — oba mogą działać obok siebie.

## Co jest w środku (`pixi.toml`)

- **ROS 2 Jazzy** (`ros-jazzy-desktop`, `rviz2`, `rqt`, `teleop_twist_keyboard`)
- **Gazebo Harmonic** (`ros-gz`, `ros-gz-sim`, `ros-gz-bridge`)
- **Nawigacja i SLAM** (`navigation2`, `nav2_bringup`, `slam_toolbox`, `twist_mux`)
- **Foxglove Bridge** (`foxglove_bridge` — opcjonalny dashboard w przeglądarce)
- **CycloneDDS** (`rmw_cyclonedds_cpp` — domyślnie włączony w `pixi.toml`, żeby `ros2 node/topic list` działało błyskawicznie na macOS)

## Pierwsze uruchomienie (na nowym komputerze)

```bash
# 1. Instalacja Pixi (macOS)
brew install pixi

# 2. Pobranie środowiska z pixi.lock (w katalogu repo)
pixi install

# 3. Zbudowanie paczek z src/ (do .pixi-ws/)
pixi run build
```

## Codzienna praca (dwa tryby)

### Tryb A: Interaktywny shell (najwygodniejszy do developmentu)

Otwórz osobne karty terminala w katalogu projektu i w każdej wpisz:

```bash
pixi shell
```

Każdy `pixi shell` automatycznie ładuje ROS 2 Jazzy oraz zbudowane paczki z `.pixi-ws/install` (przez `scripts/pixi_activate.sh`) — **nie trzeba** ręcznie robić `source`.

### Tryb B: Szybkie skróty (`pixi run`) bez wchodzenia do shella

| Komenda | Co robi |
|---|---|
| `pixi run build` | buduje paczki z `src/` do `.pixi-ws/` (`--symlink-install`) |
| `pixi run sim` | odpala symulację FOSSBota (`simple_shapes.sdf` + RViz2) |
| `pixi run sim-no-rviz` | symulacja bez RViz2 (np. gdy używasz osobnego RViz2 lub Foxglove) |
| `pixi run teleop` | sterowanie klawiaturą (`/cmd_vel`) |
| `pixi run rviz` | otwiera natywne okno `rviz2` |
| `pixi run foxglove` | uruchamia mostek WebSocket dla Foxglove Studio (`ws://localhost:8765`) |
| `pixi run nodes` | lista aktywnych nodów (`ros2 node list`) |
| `pixi run topics` | lista aktywnych topiców (`ros2 topic list`) |
| `pixi run pkgs` | lista dostępnych paczek ROS 2 |
| `pixi run clean-ws` | usuwa `.pixi-ws/` (czysty rebuild) |

## Development własnych nodów i paczek

- Własne paczki ROS 2 trzymaj w `src/`.
- Edycja istniejących plików `.py` działa **od razu bez ponownego budowania** (bo `pixi run build` używa `--symlink-install`).
- `pixi run build` uruchom ponownie tylko gdy:
  - dodasz nową paczkę (`ros2 pkg create ...`),
  - dopiszesz nowy punkt wejścia (`console_scripts`) w `setup.py`,
  - dodasz nowy plik launch/config/URDF.
- Po `pixi run build` otwórz nowy `pixi shell` (albo przeładuj środowisko), żeby nowe paczki były widoczne w `ros2 pkg list`.
- Pamiętaj: robot trzyma ostatnią komendę `/cmd_vel`, więc żeby go zatrzymać, wyślij zerowy `Twist`:
  ```bash
  ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.0}, angular: {z: 0.0}}"
  ```

## Opcjonalny frontend w przeglądarce (Foxglove Studio)

Zamiast RViz2 (lub równolegle) możesz podglądać topiki, mapę 3D, lidar i kamerę w przeglądarce:

1. Uruchom mostek:
   ```bash
   pixi run foxglove
   ```
2. Wejdź na **https://app.foxglove.dev** → *Open connection* → *Foxglove WebSocket* → `ws://localhost:8765`.

## Podłączanie się do prawdziwego FOSSBota (sieć laboratoryjna)

Domyślnie `pixi.toml` ustawia `ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST`, żeby komputery w pracowni nie mieszały sobie topiców z symulacji.

Żeby połączyć się z fizycznym robotem, nadpisz domenę i zasięg discovery przy starcie shella:

```bash
ROS_DOMAIN_ID=1 ROS_AUTOMATIC_DISCOVERY_RANGE=SUBNET pixi shell
ros2 topic list
```

*(Zastąp `1` numerem `ROS_DOMAIN_ID` swojego robota).*

## Problemy

- **Nie widać nowej paczki w `ros2 pkg list`:** uruchom `pixi run build` i otwórz nowy `pixi shell`.
- **`ros2 node list` / `ros2 topic list` pokazuje stare wpisy:** zrestartuj demona: `ros2 daemon stop && ros2 daemon start`.
- **Zduplikowane nody:** wyłącz procesy przez `pkill -f "ros2 launch"`.
