<!-- claude-projects-attribution: {"github_login":"pcriadoperez"} -->

aiohttp 3.14 made `stream_writer` a required argument of `ClientResponse`. The newest aioresponses (0.7.9) does not pass it, so every async test that mocks a response fails with `TypeError: ClientResponse.__init__() missing 1 required keyword-only argument: 'stream_writer'`.

With aiohttp 3.14.5, 11 of the tests in `tests/test_ids.py` fail, and CI runs that file first. With 3.13.5 they all pass. Only the test requirements change, so users can still install 3.14.
