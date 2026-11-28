import requests
from PyQt5.QtCore import QThread, pyqtSignal

from controller import Controller


class ChatResponseWorker(QThread):
    response_ready = pyqtSignal(str)
    request_failed = pyqtSignal(str)

    def __init__(self, prompt: str, parent=None) -> None:
        super().__init__(parent)
        self.prompt = prompt

    def run(self) -> None:
        try:
            controller = Controller()
            response = controller.getResponse(self.prompt)
            self.response_ready.emit(controller.getResponseText(response))
        except KeyError:
            self.request_failed.emit(
                "OpenRouter API key is missing. Set OPEN_ROUTER_API_KEY in .env."
            )
        except requests.RequestException as error:
            self.request_failed.emit(str(error))
