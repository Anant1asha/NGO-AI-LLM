import unittest

from aasha.orchestrator.g156_audio_pack_verifier import (
    verify_audio_pack_seal,
    verify_multilingual_audio_pack,
)


class TestG156AudioPackVerifier(unittest.TestCase):
    def test_valid_multilingual_audio_pack_and_seal(self) -> None:
        tracks = [
            {"track_id": "FRAC-HI-01", "locale": "hi-IN", "byte_size": 120_000, "track_sha256": "a" * 64},
            {"track_id": "FRAC-EN-01", "locale": "en-IN", "byte_size": 110_000, "track_sha256": "b" * 64},
            {"track_id": "FRAC-TA-01", "locale": "ta-IN", "byte_size": 130_000, "track_sha256": "c" * 64},
        ]
        pack = verify_multilingual_audio_pack(
            center_id="RURAL-CTR-156",
            resilience_cert_sha256="9" * 64,
            audio_tracks=tracks,
        )
        self.assertTrue(pack["ok"])
        self.assertEqual(pack["pack_status"], "AUDIO_PACK_VERIFIED")
        self.assertEqual(pack["track_count"], 3)
        self.assertEqual(pack["locales_covered"], ["en-IN", "hi-IN", "ta-IN"])
        self.assertEqual(pack["total_bytes"], 360_000)
        self.assertTrue(verify_audio_pack_seal(pack))

        tampered = dict(pack, total_bytes=999_999)
        self.assertFalse(verify_audio_pack_seal(tampered))

    def test_rejects_oversize_or_invalid_track_metadata(self) -> None:
        oversize = verify_multilingual_audio_pack(
            center_id="RURAL-CTR-156",
            resilience_cert_sha256="9" * 64,
            audio_tracks=[
                {"track_id": "HUGE-01", "locale": "hi-IN", "byte_size": 21_000_000, "track_sha256": "a" * 64}
            ],
        )
        self.assertFalse(oversize["ok"])
        self.assertEqual(oversize["error"], "AUDIO_PACK_EXCEEDS_20_MIB")

        bad_locale = verify_multilingual_audio_pack(
            center_id="RURAL-CTR-156",
            resilience_cert_sha256="9" * 64,
            audio_tracks=[
                {"track_id": "BAD-01", "locale": "xx-YY", "byte_size": 1000, "track_sha256": "a" * 64}
            ],
        )
        self.assertFalse(bad_locale["ok"])
        self.assertEqual(bad_locale["error"], "INVALID_AUDIO_TRACK_METADATA")


if __name__ == "__main__":
    unittest.main()
