import csv
from pathlib import Path
from shutil import which
from statistics import median
from subprocess import PIPE, run
from tempfile import TemporaryDirectory
from time import perf_counter

from owlready2 import World, sync_reasoner

folder = Path(__file__).resolve().parent
owl = folder / "amsterdam waste.owl"
program = (folder / "amsterdam_waste_management_datalog_KB.txt").read_text(encoding="utf-8-sig")
nmo = which("nmo", path=str(folder)) or which("nmo")

first_five = program[:program.index("has_part(package6, sleeve6).")]
rules = program[program.index("packaging(?P) :-"):]
times = []

for trial in range(5):
    start = perf_counter()
    world = World()
    with owl.open("rb") as source:
        world.get_ontology(owl.as_uri()).load(fileobj=source)
    sync_reasoner(world, infer_property_values=True, debug=0)
    hermit_ms = (perf_counter() - start) * 1000
    world.close()

    with TemporaryDirectory() as tmp:
        kb = Path(tmp) / "five_packages.rls"
        kb.write_text(first_five + rules, encoding="utf-8")
        start = perf_counter()
        result = run([nmo, kb.name], cwd=tmp, stdout=PIPE, text=True, check=True)
        nemo_ms = (perf_counter() - start) * 1000
    rules_ms = int(result.stdout.split("Reasoning:")[1].split("ms")[0])
    times.append([round(hermit_ms, 2), round(nemo_ms, 2), rules_ms])

medians = [median(column) for column in zip(*times)]
with (folder / "reasoning_times.csv").open("w", newline="") as file:
    writer = csv.writer(file)
    writer.writerow(["run", "hermit_total_ms", "nemo_total_ms", "nemo_rules_ms"])
    for trial, values in enumerate(times, 1):
        writer.writerow([trial, *values])
    writer.writerow(["median", *medians])

print("Median times in ms (HermiT, Nemo, Nemo rules):", *medians)
