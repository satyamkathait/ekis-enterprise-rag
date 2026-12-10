import os

from dotenv import load_dotenv
from redis import Redis


load_dotenv()

redis_url = os.getenv(
    "REDIS_URL",
    "redis://localhost:6379",
)

redis_client = Redis.from_url(
    redis_url,
    decode_responses=True,
)


def make_cache_key(question, employee_groups):
    clean_question = question.strip().lower()
    sorted_groups = sorted(employee_groups)
    group_text = ",".join(sorted_groups)

    return f"ekis:answer:{clean_question}:{group_text}"


def get_cached_answer(cache_key):
    return redis_client.get(cache_key)


def save_cached_answer(cache_key, answer, expiry_seconds=300):
    redis_client.setex(
        cache_key,
        expiry_seconds,
        answer,
    )