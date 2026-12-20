import json
from pathlib import Path


NOTEBOOK = Path(__file__).with_name("XDWD_trend_backtest.ipynb")


def main():
    notebook = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
    code_cells = [cell for cell in notebook["cells"] if cell["cell_type"] == "code"]
    for index, cell in enumerate(code_cells, start=1):
        compile(cell["source"], f"cell_{index}", "exec")
    print(f"Notebook valido: {len(notebook['cells'])} celle, {len(code_cells)} celle di codice sintatticamente valide.")


if __name__ == "__main__":
    main()
