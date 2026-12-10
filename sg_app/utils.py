from sg_app.serializers.user_serializers import CustomJWTUserAuthSerializer


def jwt_get_secret_key(user):
    return user.jwt_secret


def jwt_response_payload_handler(token, user=None, request=None):
    return {
        "token": token,
        "user": CustomJWTUserAuthSerializer(user, context={"request": request}).data,
        "verified": user.user_verified,
        "email_verified": user.email_verified,
    }
