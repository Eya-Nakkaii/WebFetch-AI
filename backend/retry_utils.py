import requests
from groq import APIConnectionError, APITimeoutError, InternalServerError, RateLimitError
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

# Only retry transient failures (connection, timeout, rate limit, 5xx) -
# never AuthenticationError/BadRequestError, which fail identically on
# every attempt and would just make a doomed request take 3x as long.
GROQ_RETRYABLE = (APIConnectionError, APITimeoutError, InternalServerError, RateLimitError)

# langchain-tavily lets requests' own network exceptions propagate; it has
# no dedicated "connection error" type of its own to catch more narrowly.
TAVILY_RETRYABLE = (requests.exceptions.ConnectionError, requests.exceptions.Timeout)


def groq_retry():
    return retry(
        reraise=True,
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type(GROQ_RETRYABLE),
    )


def tavily_retry():
    return retry(
        reraise=True,
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type(TAVILY_RETRYABLE),
    )
