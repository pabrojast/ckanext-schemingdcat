"""The author autofill must not drop the caller's DOI instructions."""

import pytest

from ckanext.schemingdcat import package_controller
from ckanext.schemingdcat.package_controller import PackageController


@pytest.fixture
def patches(monkeypatch):
    calls = []

    def get_action(name):
        if name == 'organization_show':
            return lambda context, data: {'title': 'Intergovernmental Hydrological Programme'}
        if name == 'package_patch':
            return lambda context, data: calls.append((context, data))
        raise AssertionError(name)

    monkeypatch.setattr(package_controller.toolkit, 'get_action', get_action)
    monkeypatch.setattr(package_controller.toolkit.h, 'scheming_get_dataset_schema',
                        lambda dataset_type: {'dataset_fields': [{'field_name': 'authors'}]},
                        raising=False)
    return calls


def test_doi_flags_reach_the_inner_patch(patches):
    context = {'user': 'admin', '_skip_doi_create': True, '_skip_doi_update': True,
               '_schemingdcat_metadata_job': True}
    PackageController()._autofill_author_from_org(
        context, {'id': 'pkg', 'owner_org': 'org', 'author': 'Someone'})

    (patch_context, patch_data), = patches
    assert patch_context['_skip_doi_create'] is True
    assert patch_context['_skip_doi_update'] is True
    # Only the DOI flags travel: the metadata-job flag changes how
    # schemingdcat itself processes the update.
    assert '_schemingdcat_metadata_job' not in patch_context
    assert patch_data == {'id': 'pkg', 'authors': [{'name': 'Intergovernmental Hydrological Programme'}]}


def test_no_flags_are_added_when_the_caller_has_none(patches):
    PackageController()._autofill_author_from_org(
        {'user': 'admin'}, {'id': 'pkg', 'owner_org': 'org'})

    (patch_context, _), = patches
    assert patch_context == {'ignore_auth': True, 'user': 'admin'}
