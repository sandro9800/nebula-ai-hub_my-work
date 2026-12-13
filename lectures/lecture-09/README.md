# პროდუქტის გაუმჯობესების ანალიტიკოსი

- **Product_Feedback_Analyst_Student_Assignment.pdf** — ორგვერდიანი სტუდენტური დავალება.
- **duolingo-reviews.json** — 10 მოკლე ინგლისური ნაწყვეტი Duolingo-ს მომხმარებლების საჯარო გამოხმაურებებიდან, წყაროს ბმულებით.
- **main.py** — ამოხსნის ნიმუში. კითხულობს მონაცემებს და ქმნის `report.json`-ს.

## გაშვება

გამოიყენეთ Python 3 და NVIDIA API გასაღები. კოდი პირდაპირ NVIDIA API-ს უკავშირდება (`nvidia/nemotron-3.5-bolt-e4b` მოდელი) და გასაღებს `.env` ფაილიდან კითხულობს. `python-dotenv` უკვე მითითებულია პროექტის `requirements.txt`-ში.

გახსენით ფაილების საქაღალდე PowerShell 7-ში და გაუშვით:

`.env` ფაილში ჩაწერეთ თქვენი პირადი გასაღები:

```text
NVIDIA_API_KEY=your_nvidia_api_key_here
```

შემდეგ PowerShell-იდან გაუშვით:

```powershell
python main.py
```

ანგარიში შეიქმნება იმავე საქაღალდეში. რეკომენდაციების რიგი შეიძლება შეიცვალოს. რაოდენობები პროგრამა წყაროს ID-ებით ითვლის.

## შექმნილი ფაილები

`main.py` ორ API მოთხოვნას აგზავნის: პირველი მიმოხილვებს აჯგუფებს, მეორე კი ორ პრიორიტეტულ თემასა და რეკომენდაციებს არჩევს. Python ამოწმებს წყაროს ID-ებს და თავად ითვლის უნიკალურ ჩანაწერებს. გაშვებისას იქმნება `report.json` და ორ-სამ წინადადებიანი `priority_rationale.txt`.

## Files in this folder

- `main.py` — sample solution from the hub
- `main_improved.py` — same logic as `main.py`, flat script with short comments and no functions (also removes ``` fences if the model adds them)
- `duolingo-reviews.json` — the reviews used as input
- `RESOURCES.html` — extra resources for the assignment
