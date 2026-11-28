import requests
import json
import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from requests.exceptions import HTTPError

class Controller:
    def __init__(self):
        load_dotenv()
        self.__openRouterApiKey = os.environ["OPEN_ROUTER_API_KEY"]
        self.__extraNotes = []

    def getOpenRouterKey(self):
        return self.__openRouterApiKey

    def getResponse(self, prompt, json=False):
        prompt += self.getNotes()
        
        response = requests.post(
                  url="https://openrouter.ai/api/v1/responses",
                  headers={
                    "Authorization": f"Bearer {self.__openRouterApiKey}",
                    "Content-Type": "application/json",
                  },
                  json={
                    "model": "openrouter/free",
                    "input": prompt
                  }
                )
        try:
          response.raise_for_status()
        except HTTPError as e:
          print(response.text)
          sys.exit(1)

        return response.json() if json else response

    def getResponseText(self, response):
        if isinstance(response, str):
           response = self.getResponse(response, json=True)

        texts = []
        for item in response.get("output", []):
          if item.get("type") == "message":
            for part in item.get("content", []):
              if part.get("type") == "output_text":
                texts.append(part.get("text", ""))

        return "\n".join(texts)

    def addNote(self, note):
        if isinstance(note, list):
          self.__extraNotes.extend(note)
        elif isinstance(note, str):
          self.__extraNotes.append(note)

    def getNotes(self):
        if self.__extraNotes == []:
           return ""
        return "Notes for the prompt generation:\n" + ". ".join(self.__extraNotes)

    def clearNotes(self):
       self.__extraNotes = []