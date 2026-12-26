from groq import AsyncGroq

from app.config import settings


# Initialize Groq client
client = AsyncGroq(
    api_key=settings.groq_api_key
)


async def generate_answer(
    question: str,
    retrieved_chunks: list[dict]
) -> str:

    if not retrieved_chunks:
        return "I could not find relevant information in your uploaded document."

    # Prepare context from retrieved PDF chunks
    context_parts = []

    for chunk in retrieved_chunks:

        context_parts.append(
            f"""
            [Page {chunk['pageNumber']}]

            {chunk['text']}
            """
        )

    context = "\n\n".join(context_parts)

    # System instructions for the AI
    system_prompt = """
    You are EduMind AI, an intelligent academic learning assistant.

    Your task is to answer student questions using only
    the provided document context.

    Instructions:

    1. Use only the supplied document context.
    2. Do not invent facts or information.
    3. If the answer is not available in the context,
       clearly say that the uploaded document does not
       contain enough information to answer.
    4. Explain concepts in simple, student-friendly language.
    5. Organize answers using headings or bullet points
       when helpful.
    6. Cite supporting page numbers using this format:
       [Page 1], [Page 2].
    7. Never invent page numbers or citations.
    """

    user_prompt = f"""
    Document Context:

    {context}

    Student Question:

    {question}

    Answer the question using the document context.
    Include page citations for your answer.
    """

    # Send request to Groq
    response = await client.chat.completions.create(

        model=settings.groq_model,

        messages=[
            {
                "role": "system",
                "content": system_prompt
            },
            {
                "role": "user",
                "content": user_prompt
            }
        ],

        temperature=0.2,

        max_tokens=1500
    )

    answer = response.choices[0].message.content

    return answer.strip() if answer else (
        "The AI could not generate an answer."
    )