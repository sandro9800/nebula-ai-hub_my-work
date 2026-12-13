# OpenAI API | 20 worked classroom exercises
#
# Set up the OpenAI API in VS Code on Windows
# 1. Create an API key at https://platform.openai.com/api-keys
# 2. Open this file's folder in VS Code and open a PowerShell terminal.
# 3. Install or update the OpenAI SDK.
#    python -m pip install -U openai
# 4. Replace the placeholder and run the command in the same PowerShell terminal.
#    $env:OPENAI_API_KEY = "your_api_key_here"
#    OpenAI() reads this environment variable. Set it again for a new terminal session.
# 5. Confirm Python can see the variable. The check prints True or False.
#    python -c "import os; print(bool(os.getenv('OPENAI_API_KEY')))"
# 6. Run the file from the same terminal.
#    python ".\ამოცანები.py"
#
# Running one example at a time
# The Quickstart is active when you open this file.
# To switch examples, comment out the active code block, then uncomment
# the code below the "ამოხსნა" heading of the exercise you want to run.
# In VS Code, select the code lines and press Ctrl+/ to toggle comments.
# Run the same command again.
#
# Python SDK quickstart
# https://developers.openai.com/api/docs/quickstart


# Quickstart
# Send a one-sentence story request and print the reply.
from openai import OpenAI

client = OpenAI()

# responses.create sends a request. output_text is the returned text.
response = client.responses.create(
    model="gpt-5-nano",
    input="Write a one-sentence bedtime story about a unicorn.",
)
print(response.output_text)


# 01 | მარტივი | მუზეუმის ეტიკეტი
# პირობა
# დაწერეთ ერთწინადადებიანი ინგლისური ეტიკეტი გამოგონილი გემიდან
# შემორჩენილი ხელისგულის ზომის თითბრის კომპასისთვის. მისი ანჯამა ჯერ კიდევ
# მუშაობს. აღწერა მოდელს გადაეცით input-ით, წერის წესები კი instructions-ით.
# დაბეჭდეთ ეტიკეტი.
#
# ამოხსნა
from openai import OpenAI

client = OpenAI()

# # input holds the facts. instructions tells the model how to present them.
# response = client.responses.create(
#     model="gpt-5-nano",
#     input='A palm-sized brass compass from a fictional ship. The hinge still works.',
#     instructions='Write one English sentence suitable for a museum label.',
# )
# print(response.output_text)


# 02 | მარტივი | ერთი სიტყვის თარგმნა
# პირობა
# მომხმარებელს შეაყვანინეთ ერთი ქართული სიტყვა. გაუგზავნეთ ის მოდელს და
# დაბეჭდეთ მხოლოდ მისი ინგლისური თარგმანი. მაგალითად, მომხმარებელი წერს
# „სახლი“ და მოდელი პასუხობს house.
#
# ამოხსნა
# from openai import OpenAI

# client = OpenAI()

# # input() reads from the terminal. The API's input argument sends the built string.
# word = input('Georgian word: ')
# prompt = 'Translate this Georgian word into English. Give just the translation: ' + word
# response = client.responses.create(model="gpt-6-luna", input=prompt)
# print(response.output_text)


# 03 | მარტივი | თავაზიანი შეხსენება
# პირობა
# წაიკითხეთ მოკლე შეტყობინება და სთხოვეთ მოდელს, ის ერთწინადადებიან თავაზიან
# შეხსენებად გადააკეთოს ინგლისურად. ამ ერთჯერადი მოთხოვნისთვის გამოიყენეთ
# store=False.
#
# ამოხსნა
# from openai import OpenAI

# client = OpenAI()

# message = input("Message: ")
# # store=False keeps this response from being saved for later retrieval via the API.
# response = client.responses.create(
#     model="gpt-6-luna",
#     input=message,
#     instructions='Rewrite the message as a polite reminder in one English sentence.',
#     store=False,
# )
# print(response.output_text)


# 04 | მარტივი | ნაპოვნი ნივთების დახარისხება
# პირობა
# წაიკითხეთ ნივთის აღწერა და სთხოვეთ მოდელს, აირჩიოს ერთი კატეგორია Clothing,
# Electronics ან Other. კატეგორიის მიხედვით Python-ით დაბეჭდეთ, სად უნდა
# გადაიტანონ ნივთი. გაუთვალისწინებელი ეტიკეტის შემთხვევაში დაბეჭდეთ შესაბამისი
# შეტყობინება.
#
# ამოხსნა
# from openai import OpenAI

# client = OpenAI()

# item = input("Item: ")
# response = client.responses.create(
#     model="gpt-6-luna",
#     input=item,
#     instructions='Classify the described item. Return exactly one label: Clothing, Electronics, or Other.',
# )
# # Clean the result so a space or a difference in case does not change the branch.
# label = response.output_text.strip().lower()
# if label == 'clothing':
#     print('Send to the clothes rack.')
# elif label == 'electronics':
#     print('Send to the electronics cabinet.')
# elif label == "other":
#     print("Send to review.")
# else:
#     print("Unrecognized label.")


# 05 | მარტივი | ფესტივალის სლოგანი
# პირობა
# მოაფიქრებინეთ მოდელს ერთხაზიანი ინგლისური სლოგანი გამოგონილი სასკოლო
# ფესტივალისთვის, რომელზეც მუსიკა და თამაშებია. სლოგანი მაქსიმუმ ხუთი
# სიტყვისგან უნდა შედგებოდეს. ტოკენების ზედა ზღვრისთვის გამოიყენეთ
# max_output_tokens=64.
#
# ამოხსნა
# from openai import OpenAI

# client = OpenAI()

# # The model's instructions give the word limit. max_output_tokens caps tokens.
# # Luna's 'none' reasoning setting keeps this tiny request focused on visible text.
# response = client.responses.create(
#     model="gpt-6-luna",
#     input='Write a tagline for a fictional school festival with music and games.',
#     instructions="Return only one line in English, using at most five words.",
#     reasoning={"effort": "none"},
#     max_output_tokens=64,
# )
# print(response.output_text)


# 06 | მარტივი | ახსნა ანალოგიით
# პირობა
# სთხოვეთ მოდელს, კომპიუტერში მონაცემების შენახვა ახსნას ერთი მოკლე,
# ყოველდღიური ანალოგიით. დაბეჭდეთ ანალოგია და API-ის მიერ დაბრუნებული
# შეყვანისა და გამოყვანის ტოკენების რაოდენობა.
#
# ამოხსნა
# from openai import OpenAI

# client = OpenAI()

# response = client.responses.create(
#     model="gpt-6-luna",
#     input='Explain computer storage using one short everyday analogy.',
#     reasoning={"effort": "none"},
# )
# print(response.output_text)
# # usage is part of the response object. These are counts reported by the API.
# print("Input tokens:", response.usage.input_tokens)
# print("Output tokens:", response.usage.output_tokens)


# 07 | მარტივი | ღია ბარათი კოსმოსიდან
# პირობა
# შექმენით გამოგონილი პლანეტის კვადრატული ილუსტრაცია ორი მთვარით და მიუთითეთ
# low ხარისხი. გაშიფრეთ API-დან მიღებული სურათი და შეინახეთ postcard.png
# ფაილად.
#
# ამოხსნა
import base64
from pathlib import Path

from openai import OpenAI

client = OpenAI()

# quality controls the render. size and output_format describe the requested file.
image_response = client.images.generate(
    model="gpt-image-2.6-flare",
    prompt='A colorful postcard illustration of a fictional planet with two moons, no lettering.',
    size="1024x1024",
    quality="low",
    output_format="png",
)
# The first image is a Base64 string. Decode it before writing the file.
image_base64 = image_response.data[0].b64_json
image_bytes = base64.b64decode(image_base64)
Path('postcard.png').write_bytes(image_bytes)
print("Saved", 'postcard.png')


# 08 | საშუალო | მინიშნება საიდუმლო სიტყვაზე
# პირობა
# მომხმარებელს შეაყვანინეთ საიდუმლო სიტყვა. დაბეჭდეთ ერთი ირიბი მინიშნება
# სიტყვის გამხელის გარეშე. თუ შეყვანა ცარიელია ან მხოლოდ გამოტოვებებისგან
# შედგება, სთხოვეთ მომხმარებელს სიტყვის შეყვანა და API მოთხოვნა გამოტოვეთ.
#
# ამოხსნა
# from openai import OpenAI

# client = OpenAI()

# # strip() removes surrounding whitespace. Empty input skips the API call.
# value = input('Secret word: ').strip()
# if value == "":
#     print('Enter a word.')
# else:
#     response = client.responses.create(
#         model="gpt-6-luna",
#         input=value,
#         instructions='Give one indirect clue to help a player guess the secret word. Keep the word hidden.',
#     )
#     print(response.output_text)


# 09 | საშუალო | ახსნის რეჟიმის არჩევა
# პირობა
# მომხმარებელმა აირჩიოს short ან detailed, რათა გაიგოს, რატომ ფუვდება პური.
# არჩეულ რეჟიმს მოარგეთ instructions-ისა და verbosity-ის მნიშვნელობები. უცნობი
# არჩევანისას მიუთითეთ დასაშვები ვარიანტები.
#
# ამოხსნა
# from openai import OpenAI

# client = OpenAI()

# mode = input("Mode (short/detailed): ").strip().lower()
# # The user's menu choice becomes an API setting and a clear writing instruction.
# if mode != "short" and mode != "detailed":
#     print("Choose short or detailed.")
# else:
#     if mode == "short":
#         verbosity = "low"
#         rule = "Answer in one sentence."
#     else:
#         verbosity = "medium"
#         rule = "Explain briefly, then give one example or analogy."

#     response = client.responses.create(
#         model="gpt-6-luna",
#         input='Why does bread rise?',
#         instructions=rule,
#         text={"verbosity": verbosity},
#     )
#     print(response.output_text)


# 10 | საშუალო | ღონისძიების დეტალების ამოღება
# პირობა
# წაიკითხეთ მოკლე განცხადება და სთხოვეთ მოდელს, ამოიღოს თარიღი, დრო და ადგილი
# ამ თანმიმდევრობით. დაბეჭდეთ თითოეული დასახელება და მისი მნიშვნელობა ცალკე
# ხაზზე. გამოტოვებული მნიშვნელობისთვის გამოიყენეთ Unknown.
#
# ამოხსნა
# from openai import OpenAI

# client = OpenAI()

# note = input('Announcement: ')
# # Ask for specific labels and a fallback so the result is easy to read.
# response = client.responses.create(
#     model="gpt-6-luna",
#     input=note,
#     instructions='Extract exactly three labeled lines in order: Date, Time, Location. Use Unknown for missing details. Use only the announcement.',
# )
# print(response.output_text)


# 11 | საშუალო | ფრაზები მოგზაურობისთვის
# პირობა
# განმეორებით სთხოვეთ მომხმარებელს ინგლისური სამოგზაურო ფრაზის შეყვანა და
# დაბეჭდეთ მისი ფრანგული თარგმანი. ცარიელი შეყვანა გამოტოვეთ. stop-ის
# შეყვანისას ციკლი დაასრულეთ ასოების ზომის მიუხედავად.
#
# ამოხსნა
# from openai import OpenAI

# client = OpenAI()

# while True:
#     phrase = input('Phrase (or stop): ').strip()
#     # Check local commands before calling the API.
#     if phrase.lower() == "stop":
#         break
#     if phrase == "":
#         continue

#     response = client.responses.create(
#         model="gpt-6-luna",
#         input=phrase,
#         instructions='Translate this English travel phrase into French. Return only the translation.',
#     )
#     print(response.output_text)


# 12 | საშუალო | მოთხრობის გაგრძელება
# პირობა
# სთხოვეთ მოდელს, დაიწყოს მოთხრობა შუქურის დარაჯზე და ტექსტში ერთი
# დასამახსოვრებელი ნივთი ახსენოს. იმავე კონტექსტში გაუგზავნეთ მეორე მოთხოვნა
# და სთხოვეთ, მოთხრობა ორი წინადადებით დაასრულოს ისე, რომ იგივე ნივთი
# გამოჩნდეს. დაბეჭდეთ ორივე ნაწილი.
#
# ამოხსნა
from openai import OpenAI

client = OpenAI()

opening = client.responses.create(
    model="gpt-6-luna",
    input='Start a short story about a lighthouse keeper. Include one memorable object.',
    store=True,
)
print("First:", opening.output_text)

# A previous ID supplies context. Set fresh instructions for this turn.
follow_up = client.responses.create(
    model="gpt-6-luna",
    previous_response_id=opening.id,
    input='Write an ending that brings back the memorable object.',
    instructions='Write the ending in two short sentences.',
)
print("Follow-up:", follow_up.output_text)


# 13 | საშუალო | ილუსტრაციის სტილის არჩევა
# პირობა
# მომხმარებელმა შუქურის ილუსტრაციისთვის აირჩიოს pixel ან watercolor. პიქსელური
# ილუსტრაცია კვადრატული იყოს, აკვარელი კი ვერტიკალური. შეინახეთ სურათი JPEG
# ფორმატში, lighthouse.jpg სახელით. უცნობ არჩევანზე გამოტოვეთ მოთხოვნა.
#
# ამოხსნა
# import base64
# from pathlib import Path

# from openai import OpenAI

# client = OpenAI()

# choice = input('Style (pixel/watercolor): ').strip().lower()
# # A branch sets both the style in the prompt and the image dimensions.
# if choice != "pixel" and choice != "watercolor":
#     print('Choose pixel or watercolor.')
# else:
#     if choice == 'pixel':
#         style = 'pixel art'
#         size = "1024x1024"
#     else:
#         style = 'watercolor'
#         size = "1024x1536"

#     image_response = client.images.generate(
#         model="gpt-image-2.6-flare",
#         prompt='A tiny lighthouse on a green island, in the style of ' + style,
#         size=size,
#         quality="low",
#         output_format="jpeg",
#     )
#     # The extension matches the requested output_format.
#     # Decode the first image and save it in the current folder.
#     image_bytes = base64.b64decode(image_response.data[0].b64_json)
#     Path('lighthouse.jpg').write_bytes(image_bytes)
#     print("Saved", 'lighthouse.jpg')


# 14 | საშუალო | პროდუქტის იდეა ორი აუდიტორიისთვის
# პირობა
# წაიკითხეთ პროდუქტის იდეა. მოდელს შეადგენინეთ ორი მოკლე სარეკლამო ტექსტი,
# ერთი ბავშვებისთვის და მეორე ზრდასრულებისთვის. დაბეჭდეთ ორივე ტექსტი,
# თითოეულის გამოყვანის ტოკენების რაოდენობა და ამ რაოდენობებს შორის სხვაობის
# მოდული.
#
# ამოხსნა
# from openai import OpenAI

# client = OpenAI()

# idea = input('Product idea: ')
# # Keep the input fixed and vary the instructions between requests.
# first = client.responses.create(
#     model="gpt-6-luna",
#     input=idea,
#     instructions='Write one short pitch for children in English.',
#     # reasoning={"effort": "none"},
# )
# second = client.responses.create(
#     model="gpt-6-luna",
#     input=idea,
#     instructions='Write one short pitch for adults in English.',
#     # reasoning={"effort": "none"},
# )
# first_tokens = first.usage.output_tokens
# second_tokens = second.usage.output_tokens
# print('For children:', first.output_text)
# print('For adults:', second.output_text)
# print("Output tokens:", first_tokens, "/", second_tokens)
# print("Token difference:", abs(first_tokens - second_tokens))


# 15 | შედარებით რთული | უკუკავშირის მთვლელი
# პირობა
# ციკლში წაიკითხეთ უკუკავშირი და სთხოვეთ მოდელს, თითოეული შეტყობინება
# მიაკუთვნოს Praise, Suggestion ან Complaint კატეგორიას. თითოეული კატეგორიის
# რაოდენობა Python-ში დაითვალეთ. ცარიელი ტექსტი გამოტოვეთ და stop-ის შეყვანის
# შემდეგ დაბეჭდეთ სამივე რაოდენობა.
#
# ამოხსნა
# from openai import OpenAI

# client = OpenAI()

# first_total = 0
# second_total = 0
# other_total = 0
# while True:
#     entry = input('Feedback (or stop): ').strip()
#     if entry.lower() == "stop":
#         break
#     if entry == "":
#         continue

#     response = client.responses.create(
#         model="gpt-6-luna",
#         input=entry,
#         instructions='Classify this feedback. Return exactly one label: Praise, Suggestion, Complaint.',
#     )
#     # The model supplies a label. Python owns and updates the totals.
#     category = response.output_text.strip().lower()
#     if category == 'praise':
#         first_total += 1
#     elif category == 'suggestion':
#         second_total += 1
#     elif category == 'complaint':
#         other_total += 1
#     else:
#         print("Unrecognized label.")

# print('Praise:', first_total)
# print('Suggestion:', second_total)
# print('Complaint:', other_total)


# 16 | შედარებით რთული | ვიქტორინა მინიშნებებით
# პირობა
# ჰკითხეთ მომხმარებელს, რამდენი ფეხი აქვს ობობას, რომელ პლანეტას უწოდებენ
# წითელ პლანეტას და რომელი სეზონი მოსდევს ზაფხულს. პასუხები Python-ით
# შეამოწმეთ ასოების ზომისა და კიდეებზე არსებული გამოტოვებების უგულებელყოფით.
# თითო არასწორ პასუხზე დაბეჭდეთ მოდელის ერთი მინიშნება. ბოლოს გამოიტანეთ ქულა.
#
# ამოხსნა
# from openai import OpenAI

# client = OpenAI()

# questions = ['How many legs does a spider have?', 'Which planet is called the Red Planet?', 'Which season follows summer?']
# answers = ['8', 'mars', 'autumn']
# score = 0

# # The question and its answer have the same index in the two arrays.
# for index in range(len(questions)):
#     question = questions[index]
#     expected = answers[index]
#     guess = input(question + " ").strip().lower()

#     # Python decides correctness so the score stays predictable.
#     if guess == expected:
#         score += 1
#         print("Correct.")
#     else:
#         hint = client.responses.create(
#             model="gpt-6-luna",
#             input="Quiz question: " + question + " Correct answer: " + expected,
#             instructions="Give one short clue. Keep the correct answer hidden.",
#         )
#         print("Hint:", hint.output_text)

# print("Score:", score, "/", len(questions))


# 17 | შედარებით რთული | გასაუბრება სამი კითხვით
# პირობა
# ჰკითხეთ მომხმარებელს, რომელი პოზიციისთვის ემზადება, რომელი უნარით ამაყობს და
# რის გაუმჯობესება სურს. ცარიელი პასუხისას იგივე კითხვა გაიმეორეთ. წინა
# პასუხის ID-ით დააკავშირეთ სამივე პასუხი. ბოლოს დაბეჭდეთ მოდელის მიერ
# დასახელებული ერთი ძლიერი მხარე და ერთი რჩევა.
#
# ამოხსნა
# from openai import OpenAI

# client = OpenAI()

# questions = ['What role are you practicing for?', 'What skill are you proud of?', 'What would you like to improve?']
# previous_response_id = None

# for question in questions:
#     answer = input(question + " ").strip()
#     while answer == "":
#         answer = input(question + " ").strip()

#     # Keeping the latest ID gives the final request access to all three answers.
#     turn = client.responses.create(
#         model="gpt-6-luna",
#         previous_response_id=previous_response_id,
#         input=question + " Answer: " + answer,
#         instructions="Acknowledge this answer in a few words.",
#         store=True,
#     )
#     previous_response_id = turn.id

# final = client.responses.create(
#     model="gpt-6-luna",
#     previous_response_id=previous_response_id,
#     input='Give interview feedback based on all three answers.',
#     instructions='Write one strength and one practical improvement in English.',
# )
# print('Feedback:', final.output_text)


# 18 | შედარებით რთული | მოთხრობის სახელოსნო
# პირობა
# შექმენით ციკლი, რომელიც მომხმარებლის მითითებებით გამოგონილ მოთხრობას
# აგრძელებს. ჩვეულებრივი შეტყობინებები იმავე საუბარს დაუკავშირეთ. reset-ის
# შეყვანის შემდეგ დაიწყეთ ახალი მოთხრობა, stop-ის შეყვანისას კი დაასრულეთ
# პროგრამა. ცარიელი მითითებები გამოტოვეთ.
#
# ამოხსნა
# from openai import OpenAI

# client = OpenAI()

# previous_response_id = None

# while True:
#     message = input('Story direction, reset, or stop: ').strip()
#     command = message.lower()
#     if command == "stop":
#         break
#     if command == "reset":
#         # The next request uses None and starts a new conversation.
#         previous_response_id = None
#         print('New story started.')
#         continue
#     if message == "":
#         continue

#     response = client.responses.create(
#         model="gpt-6-luna",
#         previous_response_id=previous_response_id,
#         input=message,
#         instructions='Continue the fictional story in two sentences or fewer.',
#         store=True,
#     )
#     print("AI:", response.output_text)
#     # Update inside the loop so the next valid message uses this turn.
#     previous_response_id = response.id


# 19 | შედარებით რთული | მოთხრობის ილუსტრაცია
# პირობა
# წაიკითხეთ მოთხრობის იდეა და სთხოვეთ ტექსტურ მოდელს, მის საფუძველზე
# ილუსტრაციისთვის განკუთვნილი მოთხოვნა შეადგინოს. ეს მოთხოვნა სურათის მოდელს
# გადაეცით და კვადრატული PNG სურათი story.png ფაილად შეინახეთ. თუ იდეა ან
# შედგენილი მოთხოვნა ცარიელია, სურათის გენერაცია გამოტოვეთ.
#
# ამოხსნა
# import base64
# from pathlib import Path

# from openai import OpenAI

# client = OpenAI()

# idea = input('Story idea: ').strip()
# if idea == "":
#     print('Enter a story idea.')
# else:
#     # The text model's reply becomes the input to a different endpoint.
#     prompt_response = client.responses.create(
#         model="gpt-6-luna",
#         input=idea,
#         instructions="Turn the idea into one visual prompt for a children's book illustration. Return only the image prompt.",
#     )
#     image_prompt = prompt_response.output_text.strip()
#     if image_prompt == "":
#         print("No image prompt was returned.")
#     else:
#         print("Image prompt:", image_prompt)

#         image_response = client.images.generate(
#             model="gpt-image-2.6-flare",
#             prompt=image_prompt,
#             size="1024x1024",
#             quality="low",
#             output_format="png",
#         )
#         # Decode the first image and save it in the current folder.
#         image_bytes = base64.b64decode(image_response.data[0].b64_json)
#         Path('story.png').write_bytes(image_bytes)
#         print("Saved", 'story.png')


# 20 | შედარებით რთული | პოსტერის სახელოსნო
# პირობა
# მომხმარებელს საშუალება მიეცით, პოსტერის აღწერა რამდენიმე დაკავშირებული
# შეტყობინებით დახვეწოს. render-ის შეყვანისას უახლესი აღწერიდან შექმენით ერთი
# ვერტიკალური სურათი, შეინახეთ poster.png ფაილად და დაასრულეთ პროგრამა. თუ
# მონახაზი ჯერ არ არსებობს, სთხოვეთ მისი დაწერა. stop ასრულებს პროგრამას.
#
# ამოხსნა
# import base64
# from pathlib import Path

# from openai import OpenAI

# client = OpenAI()

# previous_response_id = None
# latest_description = ""

# while True:
#     message = input('Poster idea, change, render, or stop: ').strip()
#     command = message.lower()
#     if command == "stop":
#         break
#     if command == "render":
#         if latest_description == "":
#             print("Write a draft first.")
#             continue
#         # Render the latest text draft once and end the workshop.
#         image_response = client.images.generate(
#             model="gpt-image-2.6-flare",
#             prompt=latest_description,
#             size="1024x1536",
#             quality="low",
#             output_format="png",
#         )
#         # Decode the first image and save it in the current folder.
#         image_bytes = base64.b64decode(image_response.data[0].b64_json)
#         Path('poster.png').write_bytes(image_bytes)
#         print("Saved", 'poster.png')
#         break
#     if message == "":
#         continue

#     # Each change produces a complete description to pass to the image model.
#     draft = client.responses.create(
#         model="gpt-6-luna",
#         input=message,
#         previous_response_id=previous_response_id,
#         instructions='Write a complete visual prompt for a poster based on the conversation. Return only the prompt.',
#         store=True,
#     )
#     latest_description = draft.output_text.strip()
#     print("Draft:", latest_description)
#     previous_response_id = draft.id
