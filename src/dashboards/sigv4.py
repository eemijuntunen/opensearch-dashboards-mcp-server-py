# Copyright OpenSearch Contributors
# SPDX-License-Identifier: Apache-2.0

"""AWS SigV4 authentication for Amazon OpenSearch Service."""

import hashlib
import hmac
import logging
import os
from datetime import datetime, timezone
from typing import Optional
from urllib.parse import urlparse, quote

import httpx

logger = logging.getLogger(__name__)


class SigV4Auth(httpx.Auth):
    """httpx-compatible AWS Signature V4 auth handler."""

    def __init__(self, region: str = '', service: str = 'es',
                 profile: str = '', access_key: str = '', secret_key: str = '',
                 session_token: str = ''):
        self.region = region or os.getenv('AWS_REGION', os.getenv('AWS_DEFAULT_REGION', 'us-east-1'))
        self.service = service
        self._access_key = access_key
        self._secret_key = secret_key
        self._session_token = session_token
        self._profile = profile
        self._credentials = None

    def _get_credentials(self):
        """Resolve AWS credentials via boto3 (supports env, profile, instance role, etc.)."""
        if self._access_key and self._secret_key:
            return self._access_key, self._secret_key, self._session_token

        if self._credentials is None:
            import boto3
            session = boto3.Session(profile_name=self._profile or None)
            creds = session.get_credentials()
            if creds is None:
                raise RuntimeError('No AWS credentials found')
            frozen = creds.get_frozen_credentials()
            self._credentials = (frozen.access_key, frozen.secret_key, frozen.token or '')

        return self._credentials

    def _sign(self, key: bytes, msg: str) -> bytes:
        return hmac.new(key, msg.encode('utf-8'), hashlib.sha256).digest()

    def _get_signature_key(self, key: str, date_stamp: str) -> bytes:
        k_date = self._sign(('AWS4' + key).encode('utf-8'), date_stamp)
        k_region = self._sign(k_date, self.region)
        k_service = self._sign(k_region, self.service)
        return self._sign(k_service, 'aws4_request')

    def auth_flow(self, request: httpx.Request):
        access_key, secret_key, session_token = self._get_credentials()

        now = datetime.now(timezone.utc)
        amz_date = now.strftime('%Y%m%dT%H%M%SZ')
        date_stamp = now.strftime('%Y%m%d')

        parsed = urlparse(str(request.url))
        host = parsed.hostname
        canonical_uri = quote(parsed.path or '/', safe='/-_.~')
        canonical_querystring = parsed.query or ''

        body = request.content or b''
        payload_hash = hashlib.sha256(body).hexdigest()

        headers_to_sign = {
            'host': host,
            'x-amz-date': amz_date,
            'x-amz-content-sha256': payload_hash,
        }
        if session_token:
            headers_to_sign['x-amz-security-token'] = session_token

        signed_header_keys = sorted(headers_to_sign.keys())
        signed_headers = ';'.join(signed_header_keys)
        canonical_headers = ''.join(f'{k}:{headers_to_sign[k]}\n' for k in signed_header_keys)

        canonical_request = '\n'.join([
            request.method, canonical_uri, canonical_querystring,
            canonical_headers, signed_headers, payload_hash,
        ])

        credential_scope = f'{date_stamp}/{self.region}/{self.service}/aws4_request'
        string_to_sign = '\n'.join([
            'AWS4-HMAC-SHA256', amz_date, credential_scope,
            hashlib.sha256(canonical_request.encode('utf-8')).hexdigest(),
        ])

        signing_key = self._get_signature_key(secret_key, date_stamp)
        signature = hmac.new(signing_key, string_to_sign.encode('utf-8'), hashlib.sha256).hexdigest()

        auth_header = (
            f'AWS4-HMAC-SHA256 Credential={access_key}/{credential_scope}, '
            f'SignedHeaders={signed_headers}, Signature={signature}'
        )

        request.headers['Authorization'] = auth_header
        request.headers['x-amz-date'] = amz_date
        request.headers['x-amz-content-sha256'] = payload_hash
        if session_token:
            request.headers['x-amz-security-token'] = session_token

        yield request
