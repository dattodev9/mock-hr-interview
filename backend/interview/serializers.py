"""Input validation."""
from rest_framework import serializers


class SubmitAnswerSerializer(serializers.Serializer):
    question_id = serializers.CharField(max_length=20)
    text_content = serializers.CharField(required=False, allow_null=True, allow_blank=True,
                                         trim_whitespace=False, max_length=20000)
    duration_seconds = serializers.IntegerField(required=False, min_value=0, default=0)
    audio_file = serializers.FileField(required=False)

    def validate_audio_file(self, value):
        if not value.name.lower().endswith((".m4a", ".mp3", ".wav")):
            raise serializers.ValidationError("Upload an .m4a, .mp3 or .wav file.")
        return value


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=120)
    password = serializers.CharField(max_length=200, trim_whitespace=False)


class OverrideSerializer(serializers.Serializer):
    override_score = serializers.IntegerField(min_value=1, max_value=4)
    reason = serializers.CharField(min_length=10, max_length=2000)
