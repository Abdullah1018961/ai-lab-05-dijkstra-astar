# Data files

## Included

| File | Contents |
|---|---|
| `pakistan-cities-dataset.csv` | `origin,destination,distance`: 155 roads between 112 cities, km. From my AI lab folder, unchanged. The distances are rounded and some are shorter than the straight line between the two cities. |
| `city_coordinates.csv` | `city,latitude,longitude` for the same 112 cities. **Approximate** city-centre positions (2 decimals) added for this repository. This is not the lab's coordinate file. For the 27 cities of the lab, the straight-line distance to Quetta agrees with the notebook output to within 6.3 km. |
| `example_network.csv` | **ILLUSTRATIVE.** A small office network (10 systems, 16 one-way links) **invented** to demonstrate `src/attack_tool.py`. It is not the lab data and not a real office, and every hour and cost in it is made up. |

### Columns of `example_network.csv`

Use the same columns to describe your own network.

| Column | Needed | Meaning |
|---|---|---|
| `from`, `to` | yes | one-way attack step between two systems, one row per pair |
| `effort_hours` | yes | attacker effort, 0 or more |
| `technique` | yes | short text, for example `Phishing email` |
| `attack_id` | no | MITRE ATT&CK ID such as `T1566` or `T1021.001`. If empty, the tool looks up the technique text in `src/attack_techniques.py` |
| `cut_cost` | no | defender cost of closing the link, above 0, any unit. If the column is there, every row needs a value |

## Not included

The five input files handed out for Lab 05 are **not** in this repository. They were not
re-created or guessed. If you have them, copy them into this folder with these exact names:

| File | Columns | Size used in the lab |
|---|---|---|
| `lab05_task1_attack_graph.csv` | `from`, `to`, `effort_hours`, `technique` | 35 one-way moves, 18 systems |
| `lab05_task2_network_times.csv` | `device_a`, `device_b`, `minutes`, `link_type` | 35 two-way links |
| `lab05_task2_device_names.csv` | `id`, `name` | 30 devices, `N01` to `N30` |
| `lab05_task3_pakistan_roads.csv` | `origin`, `destination`, `distance` | 43 two-way roads, 27 cities |
| `lab05_task3_city_coordinates.csv` | `city`, `latitude`, `longitude` | 27 cities |

Then these commands use the real lab data, and the three skipped tests start to run:

```bash
python src/main.py attack
python src/main.py malware
python src/main.py roads --lab --start Lahore --goal Quetta
pytest -q
```

To re-run the notebook itself, the five files must be in the same folder as the notebook.
