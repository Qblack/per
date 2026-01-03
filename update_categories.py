import csv

import yaml
from rich import pretty, print
from rich.console import Console
from rich.layout import Layout
from rich.live import Live
from rich.panel import Panel
from rich.prompt import Prompt
from rich.table import Table

UNCATEGORIZED_FILE = "./output/uncategorized.csv"
CATEGORIES_FILE_PATH = "categories.yml"


# class AutoCompleter(object):  # Custom completer
#     def __init__(self, options):
#         self.options = sorted(options)
#
#     def complete(self, text, state):
#         if state == 0:  # on first trigger, build possible matches
#             if text:  # cache matches (entries that start with entered text)
#                 self.matches = [s for s in self.options if s and s.startswith(text)]
#             else:  # no text entered, all matches possible
#                 self.matches = self.options[:]
#
#         # return match indexed by state
#         try:
#             return self.matches[state]
#         except IndexError:
#             return None
#

layout = Layout()
layout.split_column(Layout(name="upper"), Layout(name="lower"))
# layout["lower"].split_row(
#     Layout(name="left"),
#     Layout(name="right"),
# )
console = Console(style="blue")

pretty.install()


def create_category_map(cat_file) -> dict:
    category_map = []
    with open(cat_file) as fh:
        cats = yaml.load(fh, yaml.Loader)
    return cats


class Header:
    """Display header with clock."""

    def __init__(self, text):
        self.text = text

    def __rich__(self) -> Panel:
        grid = Table.grid(expand=True)
        grid.add_row(self.text)
        return Panel(grid, style="white on blue")


cats = create_category_map(CATEGORIES_FILE_PATH)
SKIPS = ["PAYMENT - THANK YOU", "PAYMENT RECEIVED - THANK YOU"]
SKIP_CONTAINS = ["TFR-TO C/C", "TD CANADA TRUST", "SCOTIA VISA", "AMEX", "TD VISA", "Cashback received", "Transfer out"]
options = list(cats.keys())
options += ["!Q", "!q", ""]

try:
    with Live(console=console) as live:
        layout["upper"].update(Header(str(sorted(list(cats.keys())))))
        with open(UNCATEGORIZED_FILE) as fh:
            dr = csv.DictReader(fh)
            for line in dr:
                place = line["Place"]
                if place in SKIPS:
                    continue
                elif any([s in place for s in SKIP_CONTAINS]):
                    continue

                layout["lower"].update(Panel(str(line)))
                console.print(layout)
                # console.print(line, style="blue", soft_wrap=True)
                # cat = console.input("What category does this belong too? (enter to skip, !q to abort): ").upper()

                cat = Prompt.ask(
                    "What category does this belong too? (enter to skip, !q to abort): ", choices=options, default=""
                ).upper()

                if cat == "":
                    continue
                if cat == "!Q":
                    break
                for key in cats.keys():
                    if key.startswith(cat):
                        cat = key
                console.print(cat, style="green")
                # like = console.input(f"What is the search key: (default {line['Place']}): ")
                like = Prompt.ask(f"What is the search key: (default {place}): ", default=place)
                if like == "":
                    like = place
                console.print(like, style="green")
                cats[cat].append(like)

except Exception as e:
    print(e)
finally:
    with open(CATEGORIES_FILE_PATH, "w") as file:
        documents = yaml.dump(cats, file)
