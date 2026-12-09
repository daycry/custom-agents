"""Exercise the sample orders exporter with a quoted CSV field."""

import csv
from io import StringIO


def export_orders(orders):
    output = StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=("order_id", "note"), lineterminator="\r\n")
    writer.writeheader()
    writer.writerows(orders)
    return output.getvalue()


if __name__ == "__main__":
    orders = [{"order_id": "A-001", "note": 'red, "large"'}]
    result = export_orders(orders)
    assert result.splitlines()[0] == "order_id,note"
    assert list(csv.DictReader(StringIO(result))) == orders
    print(*result.splitlines(), sep="\n")
    print("PASS: header order and CSV quoting")
