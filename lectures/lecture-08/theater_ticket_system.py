"""Small theater ticket chatbot."""

import os
import random

from dotenv import load_dotenv
from openai import OpenAI

ROWS = "ABCDE"
SEATS_PER_ROW = 8
SHOWTIME = "19:00"
TICKET_PRICE = 12.50


def generate_seat_map() -> dict[str, bool]:
    seats = {
        f"{row}{number}": random.random() < 0.75
        for row in ROWS
        for number in range(1, SEATS_PER_ROW + 1)
    }
    if all(seats.values()):
        seats[random.choice(list(seats))] = False
    elif not any(seats.values()):
        seats[random.choice(list(seats))] = True
    return seats


def format_seat_map(seats: dict[str, bool]) -> str:
    lines = [
        "Seat map (O = available, X = unavailable):",
        "    " + " ".join(str(number) for number in range(1, SEATS_PER_ROW + 1)),
    ]
    for row in ROWS:
        status = " ".join(
            "O" if seats[f"{row}{number}"] else "X"
            for number in range(1, SEATS_PER_ROW + 1)
        )
        lines.append(f"{row}:  {status}")
    return "\n".join(lines)


def select_film(client: OpenAI) -> str:
    response = client.responses.create(
        model="gpt-6.2-astra",
        tools=[{"type": "web_search"}],
        input=(
            "Search the live web for real feature films. Choose one film title at random "
            "from the results you find. Do not use a preset list or invent a title. "
            "Return only the film title, with no extra text."
        ),
    )
    film = response.output_text.strip().strip("\"'")
    if not film:
        raise RuntimeError("Web search did not return a film title.")
    return film


def build_instructions(film: str, seats: dict[str, bool]) -> str:
    available_seats = [seat for seat, available in seats.items() if available]
    unavailable_seats = [seat for seat, available in seats.items() if not available]
    available_seat_text = ", ".join(available_seats) or "none"
    unavailable_seat_text = ", ".join(unavailable_seats) or "none"
    return f"""
You are a helpful theater ticket assistant.
The film selected from live web search for this run is {film}.
Its showtime is {SHOWTIME}, and each ticket costs ${TICKET_PRICE:.2f}.
Available seat IDs: {available_seat_text}.
Unavailable seat IDs: {unavailable_seat_text}.
Only suggest seats listed as available. Confirm the film, showtime, seats, quantity,
and total price. To try the demo checkout, tell the user to type 'book'.
This is a payment simulation only: no real payment or reservation is made.
Be brief and friendly.
"""


def run_demo_checkout(seats: dict[str, bool]) -> None:
    while True:
        requested_seats = input("Enter available seat IDs, separated by commas: ")
        selected_seats = [seat.strip().upper() for seat in requested_seats.split(",")]
        if not all(selected_seats) or len(set(selected_seats)) != len(selected_seats):
            print("Enter each seat ID once, for example A1,A2.")
            continue

        unavailable = [seat for seat in selected_seats if not seats.get(seat, False)]
        if unavailable:
            print(f"These seats are unavailable or invalid: {', '.join(unavailable)}")
            continue
        break

    total = TICKET_PRICE * len(selected_seats)
    while True:
        confirmation = input(
            f"Total: ${total:.2f}. Type PAY to simulate payment or CANCEL: "
        ).strip().upper()
        if confirmation == "CANCEL":
            print("Checkout cancelled; no payment was made.")
            return
        if confirmation == "PAY":
            break
        print("Please type PAY or CANCEL.")

    for seat in selected_seats:
        seats[seat] = False
    print(
        f"Demo payment accepted for ${total:.2f}. No real money was charged. "
        f"Seats {', '.join(selected_seats)} are now unavailable in this run."
    )
    print(format_seat_map(seats))


def main() -> None:
    load_dotenv()
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is missing. Add it to the .env file before running.")

    client = OpenAI(api_key=api_key)
    film = select_film(client)
    seats = generate_seat_map()
    seat_map = format_seat_map(seats)
    messages = [{"role": "system", "content": build_instructions(film, seats)}]

    print(f"Theater ticket chatbot - this run's film: {film}")
    print(seat_map)
    print("Type 'book' to try demo checkout, or 'exit' to stop.")

    while True:
        user_text = input("You: ").strip()
        if user_text.lower() == "exit":
            print("Goodbye!")
            break
        if user_text.lower() in {"book", "checkout", "pay"}:
            run_demo_checkout(seats)
            messages[0]["content"] = build_instructions(film, seats)
            continue

        messages.append({"role": "user", "content": user_text})
        response = client.responses.create(
            model="gpt-6.2-astra",
            input=messages,
        )
        answer = response.output_text
        messages.append({"role": "assistant", "content": answer})
        print(f"Theater: {answer}")


if __name__ == "__main__":
    main()
