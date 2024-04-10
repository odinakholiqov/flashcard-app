from oauthlib.oauth2 import WebApplicationClient
import requests
import random
import secrets
from django.http.response import HttpResponseRedirect, HttpResponse
from django.views.generic.base import TemplateView
from django.shortcuts import render
from django.contrib import messages

GITHUB_OAUTH_CALLBACK_URL = "https://odinakholikov.pythonanywhere.com/accounts/callback"
GITHUB_OAUTH_TOKEN_URL = "https://github.com/login/oauth/access_token"
GITHUB_OAUTH_CLIENT_ID = "92a43957160b4a678c9b"
GITHUB_OAUTH_CLIENT_SECRET = "44c1daa0f23016b7696721c24e90610d8aa0830e"
GITHUB_OAUTH_URL = "https://github.com/login/oauth/authorize"
GITHUB_OAUTH_SCOPE = ['read:user']

def github_login(request):
    client = WebApplicationClient(client_id=GITHUB_OAUTH_CLIENT_ID)

    request.session["state"] = secrets.token_urlsafe(16)

    url = client.prepare_request_uri(
        GITHUB_OAUTH_URL,
        redirect_uri=GITHUB_OAUTH_CALLBACK_URL,
        scope=GITHUB_OAUTH_SCOPE,
        state=request.session["state"],
        allow_signup="false"
    )

    print('authorization_url', url)

    return HttpResponseRedirect(url)

class CallbackView(TemplateView):
    def get(self, request, *args, **kwargs):
        data = self.request.GET
        code = data["code"]
        state = data["state"]

        print(f"code={code}, state={state}")

        if self.request.session["state"] != state:
            messages.add_message(
                self.request,
                messages.ERROR,
                "State information mismatch"
            )
            return HttpResponseRedirect("welcome")
        else:
            del self.request.session["state"]

        # 2. fetch access token
        client = WebApplicationClient(client_id=GITHUB_OAUTH_CLIENT_ID)

        data = client.prepare_request_body(
            code=code,
            redirect_uri=GITHUB_OAUTH_CALLBACK_URL,
            client_id=GITHUB_OAUTH_CLIENT_ID,
            client_secret=GITHUB_OAUTH_CLIENT_SECRET

        )

        response = requests.post(GITHUB_OAUTH_TOKEN_URL, data)
        client.parse_request_body_response(response.text)
        
        access_token = client.token.get("access_token")
        print("access token:", access_token)
        
        # 3. obtain user info
        header = {
            "Authorization": f"Bearer {access_token}"
        }

        response = requests.get("https://api.github.com/user", header)
        json_dict  = response.json()

        print("user profile", json_dict)

        self.request.session['profile'] = json_dict
        return HttpResponseRedirect("welcome")

class WelcomeView(TemplateView):
    template_name = "accounts/welcome.html"