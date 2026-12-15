import csv
from datetime import datetime, timezone
from io import BytesIO, StringIO

from fastapi.responses import Response
from reportlab.pdfgen.canvas import Canvas


def stamp(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%d %H:%M")


def download(rows, fmt):
    if fmt == "csv":
        buf = StringIO()
        writer = csv.writer(buf)
        writer.writerow(["minute_utc", "flows", "alerts"])
        writer.writerows((stamp(r["timestamp"]), r["flows"], r["alerts"]) for r in rows)
        data = buf.getvalue()
        mime = "text/csv"
    else:
        buf = BytesIO()
        c = Canvas(buf, pagesize=(600, 820))
        c.setTitle("PacketGaze | Hourly telemetry")
        c.setFillColorRGB(0.04, 0.12, 0.18)
        c.rect(0, 680, 600, 140, fill=1, stroke=0)
        c.setFillColorRGB(0.35, 0.9, 0.78)
        c.setFont("Helvetica-Bold", 20)
        c.drawString(32, 777, "PacketGaze  /  Hourly telemetry")
        c.setFillColorRGB(1, 1, 1)
        c.setFont("Helvetica", 11)
        c.drawString(
            32,
            748,
            stamp(rows[0]["timestamp"])
            + " to "
            + stamp(rows[-1]["timestamp"])
            + " UTC",
        )
        c.drawString(
            32,
            712,
            f"{sum(r['flows'] for r in rows):,} flows    /    {sum(r['alerts'] for r in rows):,} alerts",
        )
        c.setFont("Courier", 10)
        for i, r in enumerate(rows):
            x = 32 + 280 * (i // 30)
            y = 620 - 18 * (i % 30)
            c.setFillColorRGB(0.05, 0.18, 0.24)
            if i % 30 == 0:
                c.drawString(x, 648, "UTC          FLOWS      ALERTS")
            c.drawString(
                x, y, f"{stamp(r['timestamp'])[-5:]} {r['flows']:12,} {r['alerts']:11,}"
            )
        c.setFont("Helvetica", 10)
        c.drawString(
            32,
            44,
            "All sources combined. Current minute is partial. Empty minutes show zero recorded flows.",
        )
        c.save()
        data = buf.getvalue()
        mime = "application/pdf"
    return Response(
        data,
        media_type=mime,
        headers={
            "Content-Disposition": f'attachment; filename="packetgaze-hour.{fmt}"',
            "Cache-Control": "no-store",
        },
    )
