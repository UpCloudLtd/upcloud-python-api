import pytest
import responses

from upcloud_api.api import API
from upcloud_api.errors import UpCloudAPIError, UpCloudClientError

URL = 'https://api.upcloud.com/1.3/server'


@pytest.fixture
def api():
    return API('Basic dGVzdDp0ZXN0')


class TestErrorResponses:
    @pytest.mark.parametrize(
        'status, reason, body, content_type',
        [
            (502, 'Bad Gateway', '<html><body>502 Bad Gateway</body></html>', 'text/html'),
            (503, 'Service Unavailable', 'upstream connect error', 'text/plain'),
        ],
    )
    @responses.activate
    def test_non_json_error_body_raises_api_error(self, api, status, reason, body, content_type):
        responses.add(responses.GET, URL, status=status, body=body, content_type=content_type)

        with pytest.raises(UpCloudAPIError) as exc_info:
            api.get_request('/server')

        assert isinstance(exc_info.value, UpCloudClientError)
        assert exc_info.value.error_code == status
        assert exc_info.value.error_message == reason

    @responses.activate
    def test_non_object_json_error_body_raises_api_error(self, api):
        responses.add(responses.GET, URL, status=500, json=['unexpected'])

        with pytest.raises(UpCloudAPIError) as exc_info:
            api.get_request('/server')

        assert exc_info.value.error_code == 500
        assert 'unexpected' in exc_info.value.error_message

    @responses.activate
    def test_json_error_body_is_unchanged(self, api):
        responses.add(
            responses.GET,
            URL,
            status=429,
            json={'error': {'error_code': 'RATE_LIMIT', 'error_message': 'slow down'}},
        )

        with pytest.raises(UpCloudAPIError) as exc_info:
            api.get_request('/server')

        assert exc_info.value.error_code == 'RATE_LIMIT'
        assert exc_info.value.error_message == 'slow down'

    @responses.activate
    def test_empty_success_body_returns_empty_dict(self, api):
        responses.add(responses.GET, URL, status=200, body='')

        assert api.get_request('/server') == {}
