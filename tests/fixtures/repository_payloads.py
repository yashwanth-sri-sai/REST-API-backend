VALID_POST_PAYLOAD = {
    "url": "https://github.com/tiangolo/fastapi"
}

INVALID_POST_PAYLOAD_GITLAB = {
    "url": "https://gitlab.com/example/repo"
}

INVALID_POST_PAYLOAD_BITBUCKET = {
    "url": "https://bitbucket.org/example/repo"
}

INVALID_POST_PAYLOAD_MALFORMED = {
    "url": "https://github.com/malformed-only-one-segment"
}

INVALID_POST_PAYLOAD_NON_HTTPS = {
    "url": "http://github.com/tiangolo/fastapi"
}

INVALID_POST_PAYLOAD_MISSING_PATH = {
    "url": "https://github.com/"
}
