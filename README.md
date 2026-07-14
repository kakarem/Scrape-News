# Kaohoon News Scraper (GitHub Actions)

หลีกเลี่ยง Cloudflare block ที่เกิดขึ้นเมื่อรันบน Databricks (IP ของ cloud provider โดน block) โดยย้ายมารันบน GitHub Actions runner แทน แล้วให้ Databricks ดึงผลลัพธ์ (CSV) ไปใช้ทีหลัง

## วิธี Setup

1. สร้าง repo ใหม่บน GitHub (public หรือ private ก็ได้ — private ก็ยังมี free minutes ให้)
2. Push โฟลเดอร์นี้ทั้งหมดขึ้น repo (ต้องมี path `.github/workflows/scrape.yml` ตรงตำแหน่งเดิม)
3. เข้าไปที่แท็บ **Actions** ของ repo แล้วกด **Run workflow** เพื่อทดสอบรันครั้งแรกด้วยตัวเอง (ไม่ต้องรอ schedule)
4. ถ้ารันผ่าน จะเห็นไฟล์ `kaohoon_news.csv` ถูก commit กลับเข้า repo อัตโนมัติ

## ปรับ schedule

แก้บรรทัด cron ใน `scrape.yml`:
```yaml
- cron: '0 1 * * *'   # นาที ชั่วโมง วัน เดือน วันในสัปดาห์ (เวลา UTC)
```

## ปรับจำนวนหน้าที่ scrape

แก้ `--pages 20` ใน step "Run scraper" (เช่น `--pages 5` ถ้าอยากได้แค่ข่าวล่าสุด)

## ฝั่ง Databricks: อ่านไฟล์ผลลัพธ์

ถ้า repo เป็น public ใช้ `raw.githubusercontent.com` อ่านตรงได้เลย (โดเมนนี้มักอยู่ใน allowlist ของ Databricks workspace อยู่แล้ว):

```python
import pandas as pd

kaohoon_news = pd.read_csv(
    "https://raw.githubusercontent.com/<your-user>/<your-repo>/main/kaohoon_news.csv"
)
```

ถ้า repo เป็น private ต้องดึงผ่าน GitHub API พร้อม token แทน:

```python
import requests, pandas as pd, io

token = dbutils.secrets.get(scope="your-scope", key="github-token")
url = "https://raw.githubusercontent.com/<your-user>/<your-repo>/main/kaohoon_news.csv"
resp = requests.get(url, headers={"Authorization": f"token {token}"})
kaohoon_news = pd.read_csv(io.StringIO(resp.text))
```

## หมายเหตุ

- ไม่ต้องใช้ API key หรือ proxy แบบเสียเงินใดๆ
- IP ของ GitHub Actions runner ไม่ได้อยู่ในกลุ่มที่ Cloudflare ของ kaohoon.com block (ต่างจาก IP ของ Databricks cluster ที่อยู่บน cloud provider ใหญ่)
- ถ้าวันไหน GitHub Actions runner ดันโดน block ขึ้นมา (เกิดขึ้นได้แต่ไม่บ่อย) ให้สลับไปใช้ `cloudscraper` หรือรันบนเครื่อง local ตาม schedule แทนชั่วคราว
