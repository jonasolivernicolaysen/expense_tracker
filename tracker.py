import pandas as pd
from pandas.errors import EmptyDataError
import csv
import typer
from pathlib import Path
from datetime import datetime
from enum import Enum

app = typer.Typer()

HEADERS = ["id", "amount", "timestamp", "category"]

class Category(str, Enum):
    rent = "rent"
    subscriptions = "subscriptions"
    clothes = "clothes"
    food = "food"
    other = "other"

    def __repr__(self) -> str:
        return self.value
    

@app.command()
def create_csv(name: str):
    try:
        ledger = Ledger.create(name)
        typer.echo(f"created ledger {ledger.name}")
    except FileExistsError as e:
        typer.echo(str(e))

@app.command()
def add_funds(tracker: str, amount: float, category: Category):
    ledger = Ledger(tracker)
    
    try:
        new_transaction = ledger.add(amount=amount, category=category)
        typer.echo(f"Added transaction id: {new_transaction.id}: {new_transaction.amount} in {new_transaction.category} at {new_transaction.timestamp}")
    except FileNotFoundError as e:
        typer.echo(str(e))

@app.command()
def remove_funds(tracker: str, row_id: int):
    try:
        ledger = Ledger(tracker)
        removed = ledger.remove(row_id=row_id)
        if removed:
            typer.echo(f"Transaction with id {row_id} successfully removed from {ledger.name}")
        else:
            typer.echo(f"Transaction with id {row_id} not in {ledger.name}")
    except FileNotFoundError as e:
        typer.echo(str(e))

@app.command()
def load_funds(tracker: str):
    ledger = Ledger(tracker)
    ledger.load()

@app.command()
def load_funds_by_month(tracker: str, month_nr: int):
    ledger = Ledger(tracker)
    ledger.load_by_month(month_nr=month_nr)

@app.command()
def sum_funds_by_month(tracker: str, month_nr: int):
    ledger = Ledger(tracker)
    ledger.sum_by_month(month_nr=month_nr)
  
@app.command()
def load_funds_by_category(tracker: str, category: Category):
    ledger = Ledger(tracker)
    ledger.load_by_category(category=category)

@app.command()
def sum_funds_by_category(tracker: str, category: Category):
    ledger = Ledger(tracker)
    ledger.sum_by_category(category=category)


# this class represents a single transaction
class Transaction:
    id: int
    amount: float
    timestamp: str
    category: Category

    def __init__(self, id, amount, timestamp, category):
        self.id = id
        self.amount = amount
        self.timestamp = timestamp
        self.category = category


# this class represents the complete record of transactions
class Ledger:
    def __init__(self, name: str, folder: Path = Path("expense_trackers")) -> None:
        self.name = name
        if not self.name[-4:] == ".csv":
            self.name = self.name + ".csv"
        self.folder = folder
        self.filepath = self.folder / f"{self.name}"

        if not self.filepath.exists():
            raise FileNotFoundError(f"Ledger {self.filepath} does not exist")

    @classmethod
    def create(cls, name: str, folder: Path = Path("expense_trackers")) -> "Ledger":
        name = name if name.endswith(".csv") else f"{name}.csv"
        filepath = folder / name

        if filepath.exists():
            raise FileExistsError(f"Ledger {name} already exists")
        with filepath.open("w", newline="", encoding="utf-8") as file:
                csv.writer(file).writerow(HEADERS) 
        return cls(name, folder)
    
    
    def add(self, amount: float, category: Category):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
        try:
            current_max = 0
            with open(self.filepath, "r", newline='', encoding="utf-8") as file:
                reader = csv.reader(file)
                next(reader, None)
                for row in reader:
                    if not row:
                        continue
                    try:   
                        curr = int(row[0])
                    except (ValueError, IndexError):
                        continue
                    if curr > current_max:
                        current_max = int(row[0])
        except Exception as e:
            print(e)

        new_transaction = Transaction(id=current_max+1, amount=amount, timestamp=timestamp, category=category)
        parsable_transaction = [new_transaction.id, new_transaction.amount, new_transaction.timestamp, new_transaction.category]

        try:
            with open(self.filepath, "a", newline='', encoding="utf-8") as file:
                writer = csv.writer(file)
                writer.writerow(parsable_transaction)
        except Exception as e:
            print(e)
    
        print("This ledger does not exist")
        return new_transaction


    def remove(self, row_id):
        rows_to_keep = []
        removed = False
        try:
            with open(self.filepath, "r", newline='', encoding="utf-8") as file:
                reader = csv.reader(file)
                header = next(reader)
                rows_to_keep.append(header)


                for row in reader:
                    if not row:
                        continue
                    if row[0].isdigit() and int(row[0]) == row_id:
                        removed = True
                        continue
                    else:
                        rows_to_keep.append(row)
                        
                with open(self.filepath, "w", newline='', encoding="utf-8") as file:
                    writer = csv.writer(file)
                    writer.writerows(rows_to_keep)   
            return removed
        
        except Exception as e:
            print(e)    

        
    def load(self):
        try:
            df = pd.read_csv(self.filepath)
            print(df)
        except EmptyDataError:
            typer.echo(f"This file doesn't have any values")


    def load_by_month(self, month_nr):
        try:
            df = pd.read_csv(self.filepath)
            if df.empty:
                return
            
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            # filter the dataframe by month
            filtered_by_month = df[df["timestamp"].dt.month == month_nr]
            print(filtered_by_month)
        except EmptyDataError:
            typer.echo(f"This file doesn't have any values")


    def load_by_category(self, category: Category):
        try:

            df = pd.read_csv(self.filepath)
            if df.empty:
                return
            
            filtered_by_category = df[df["category"] == category]
            print(filtered_by_category)
        except EmptyDataError:
            typer.echo(f"This file doesn't have any values")


    def sum_by_month(self, month_nr):
        try:
            df = pd.read_csv(self.filepath)
            if df.empty:
                return
            
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            # filter the dataframe by month
            filtered_by_month = df[df["timestamp"].dt.month == month_nr]

            total = filtered_by_month["amount"].astype(float).sum()
            print(f"Total amount spent for month nr {month_nr} is {total}")
        except EmptyDataError:
            typer.echo(f"This file doesn't have any values")


    def sum_by_category(self, category: Category):
        try:

            df = pd.read_csv(self.filepath)
            if df.empty:
                return
            
            filtered_by_category = df[df["category"] == category.value]
            total = filtered_by_category["amount"].astype(float).sum()
            print(f"Total amount spent for category {category.value} is {total}")
        except EmptyDataError:
            typer.echo(f"This file doesn't have any values")


if __name__ == "__main__":
    app()
