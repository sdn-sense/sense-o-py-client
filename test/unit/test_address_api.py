import json
import pytest

from sense.client.address_api import AddressApi
from test.unit.stubs import SENTINEL, StubRequestWrapper


@pytest.fixture
def stub():
    return StubRequestWrapper()


@pytest.fixture
def api(stub):
    return AddressApi(req_wrapper=stub)


# ---------------------------------------------------------------------------
# Helper: pull the parsed JSON body out of the recorded stub call
# ---------------------------------------------------------------------------

def _body(stub, call_index=0):
    """Return the parsed JSON body_params from the nth recorded request."""
    _, _, kwargs = stub.calls[call_index]
    return json.loads(kwargs['body_params'])


# ---------------------------------------------------------------------------
# Baseline: allocate_address without suggested_range (regression guard)
# ---------------------------------------------------------------------------

def test_allocate_address_no_hint(api, stub):
    """suggestedRange must be absent when suggested_range is not passed."""
    result = api.allocate_address('MyPool', 'IPv6', 'alloc1', batch='subnet', netmask='/64')
    assert result is SENTINEL
    body = _body(stub)
    assert body['type'] == 'IPv6'
    assert body['name'] == 'alloc1'
    assert body['allocate']['batch'] == 'subnet'
    assert body['allocate']['netmask'] == '/64'
    assert 'suggestedRange' not in body['allocate']


def test_allocate_address_none_hint(api, stub):
    """Explicitly passing suggested_range=None must not inject suggestedRange."""
    api.allocate_address('MyPool', 'IPv6', 'alloc1', batch='subnet', netmask='/64',
                         suggested_range=None)
    body = _body(stub)
    assert 'suggestedRange' not in body['allocate']


# ---------------------------------------------------------------------------
# Single subnet hint
# ---------------------------------------------------------------------------

def test_allocate_address_single_subnet_hint(api, stub):
    """A single CIDR hint is forwarded verbatim as suggestedRange."""
    hint = '2001:48d0:3001:111::/64'
    api.allocate_address('MyPool', 'IPv6', 'alloc1', batch='subnet', netmask='/64',
                         suggested_range=hint)
    body = _body(stub)
    assert body['allocate']['suggestedRange'] == hint


# ---------------------------------------------------------------------------
# Comma-separated list hint
# ---------------------------------------------------------------------------

def test_allocate_address_comma_separated_hint(api, stub):
    """A comma-separated list of ranges is forwarded verbatim as suggestedRange.

    SENSE-O interprets the comma-separated string server-side; the client must
    not split, validate, or transform it in any way.
    """
    hint = '2001:48d0:3001:111::/64,2001:48d0:3001:222::/64'
    api.allocate_address('MyPool', 'IPv6', 'alloc1', batch='subnet', netmask='/64',
                         suggested_range=hint)
    body = _body(stub)
    assert body['allocate']['suggestedRange'] == hint


# ---------------------------------------------------------------------------
# Single address and range forms
# ---------------------------------------------------------------------------

def test_allocate_address_single_address_hint(api, stub):
    """A single address (no prefix length) is forwarded as-is."""
    hint = '2001:48d0:3001:111::1'
    api.allocate_address('MyPool', 'IPv6', 'alloc1', batch='subnet', netmask='/64',
                         suggested_range=hint)
    body = _body(stub)
    assert body['allocate']['suggestedRange'] == hint


def test_allocate_address_range_hint(api, stub):
    """A start–end range notation is forwarded as-is."""
    hint = '2001:48d0:3001:111::1-2001:48d0:3001:111::ff'
    api.allocate_address('MyPool', 'IPv6', 'alloc1', batch='subnet', netmask='/64',
                         suggested_range=hint)
    body = _body(stub)
    assert body['allocate']['suggestedRange'] == hint


# ---------------------------------------------------------------------------
# Convenience wrappers are unaffected (opt-in guard)
# ---------------------------------------------------------------------------

def test_allocate_ipv6_subnet_no_hint(api, stub):
    """Convenience wrapper must not inject suggestedRange — opt-in only."""
    api.allocate_ipv6_subnet('MyPool', 'alloc1', netmask='/64')
    body = _body(stub)
    assert 'suggestedRange' not in body['allocate']


# ---------------------------------------------------------------------------
# HTTP method and path are correct regardless of hint
# ---------------------------------------------------------------------------

def test_allocate_address_posts_to_correct_path(api, stub):
    """Regardless of suggested_range, the request must be a POST to /address/allocate/{pool}."""
    api.allocate_address('MyPool', 'IPv6', 'alloc1', batch='subnet', netmask='/64',
                         suggested_range='2001:db8::/32')
    method, path, _ = stub.calls[0]
    assert method == 'POST'
    assert path == '/address/allocate/MyPool'
