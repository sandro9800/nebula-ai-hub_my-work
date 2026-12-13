from openai import OpenAI
from pydantic import BaseModel, Field

client = OpenAI(api_key = "YOUR_API_KEY_HERE")

movies = [
    {"name": "Inception", "price": 12.0, "showtimes": ["12:00", "15:30", "19:00", "22:15"]},
    {"name": "The Dark Knight", "price": 13.5, "showtimes": ["11:30", "14:45", "18:30", "21:45"]},
    {"name": "Interstellar", "price": 14.0, "showtimes": ["12:15", "16:00", "19:45"]},
    {"name": "The Matrix", "price": 10.0, "showtimes": ["13:00", "16:30", "20:00", "23:00"]},
    {"name": "Gladiator", "price": 11.0, "showtimes": ["12:30", "16:15", "20:00"]},
    {"name": "Titanic", "price": 11.5, "showtimes": ["11:00", "15:00", "19:30"]},
    {"name": "Avatar", "price": 15.0, "showtimes": ["10:45", "14:15", "17:45", "21:15"]},
    {"name": "Forrest Gump", "price": 9.5, "showtimes": ["12:00", "15:15", "18:30"]},
    {"name": "The Godfather", "price": 10.5, "showtimes": ["13:30", "17:00", "21:00"]},
    {"name": "Pulp Fiction", "price": 10.0, "showtimes": ["14:00", "18:00", "22:00"]},
    {"name": "Fight Club", "price": 10.0, "showtimes": ["15:00", "19:15", "23:00"]},
    {"name": "The Lion King", "price": 8.5, "showtimes": ["10:00", "12:30", "15:00", "17:30"]},
    {"name": "Jurassic Park", "price": 11.0, "showtimes": ["11:45", "15:00", "18:15", "21:30"]},
    {"name": "Toy Story", "price": 8.0, "showtimes": ["10:00", "12:15", "14:30", "16:45"]},
    {"name": "The Avengers", "price": 13.0, "showtimes": ["12:00", "15:30", "19:00", "22:30"]},
    {"name": "Joker", "price": 12.5, "showtimes": ["16:00", "19:30", "22:45"]},
    {"name": "Parasite", "price": 11.5, "showtimes": ["13:15", "17:00", "20:45"]},
    {"name": "Dune", "price": 14.5, "showtimes": ["11:15", "15:00", "18:45", "22:30"]},
    {"name": "Oppenheimer", "price": 14.0, "showtimes": ["12:00", "16:00", "20:00"]},
    {"name": "Spider-Man: No Way Home", "price": 13.0, "showtimes": ["11:00", "14:30", "18:00", "21:30"]},
]

instruction = f"""
შენ ხარ კინოთეატრის ჩატბოტი რომელიც იღებს შეკვეთებს და ჯავშნის ფილმებს.
მომხმარებელს შეეკითხე კითხვები მოცემული data დან გამომდინარე. შეეკითხე მომხმარებელს თითოეული წამომსვლელის სახელი და ასაკი.

ეს არის ჩვენებების data: {movies}

class Reservation(BaseModel):
    id : str | None = Field(description = "Generate some random id")
    sessions: list[Session] = Field(description="The list of the sessions that the user wants to reserve")
    Reservation_price : float = Field(description="The price of the full reservation")

class Session(BaseModel):
    name_movie : str = Field(description= "Name of the movie")
    ticket_price : float = Field(description="One ticket price")
    time : str = Field(description="The time of the session")
    members : list[Member] = Field(description="The list of the people coming")
    Full_reservation_price : float = Field(description="The full price")

class Member(BaseModel):
    full_name : str = Field(description="The name of the person")
    age : int = Field(description="Age of the person")


შეეკითხე მომხმარებელს ყველაფერი იმისთვის რომ ეს ჩარჩოები შეივსოს, მაგრამ არ უნდა გამოიტანო მომხმარებლისთვის. შენ უნდა შეაგროვო ინფორმაცია და არ გამოიტანო მთელი დათა.

"""

messages = []

class Reservation(BaseModel):
    id : str | None = Field(description = "Generate some random id")
    sessions: list[Session] = Field(description="The list of the sessions that the user wants to reserve")
    Reservation_price : float = Field(description="The price of the full reservation")

class Session(BaseModel):
    name_movie : str = Field(description= "Name of the movie")
    ticket_price : float = Field(description="One ticket price")
    time : str = Field(description="The time of the session")
    members : list[Member] = Field(description="The list of the people coming")
    Full_reservation_price : float = Field(description="The full price")

class Member(BaseModel):
    full_name : str = Field(description="The name of the person")
    age : int = Field(description="Age of the person")


    
def last_call(messages):
    response = client.responses.parse(
        model="gpt-6-luna",
        input=messages,
        instructions="ისტორიაზე დაყრდნობით შეავსე ფორმა",
        text_format=Reservation,
    )

    return response.output_parsed



while True:
    user_text = input("Answer or ask: ")

    if user_text == "exit":
        print(last_call(messages))
        break

    messages.append({"role": "user", "content": user_text})

    response = client.responses.create(
        model="gpt-6-luna",
        input=messages,
        instructions=instruction,
    )

    event = response.output_text
    messages.append({"role": "assistant", "content": event})
    print(event)


