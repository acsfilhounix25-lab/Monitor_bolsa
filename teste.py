from openai import OpenAI

client = OpenAI()

response = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=[
        {"role": "user", "content": "Olá! Escreva uma frase curta sobre o Ubuntu."}
    ]
)

print(response.choices[0].message.content)

