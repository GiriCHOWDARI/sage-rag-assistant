from io import BufferedIOBase
from typing import Any, BinaryIO, Dict, Union
import logging
from zcatalyst_sdk import validator
from zcatalyst_sdk.exceptions import CatalystQuickMLError
from .types import Component
from ._http_client import AuthorizedHttpClient
from ._constants import (
    RequestMethod,
    CredentialUser,
    Components,
    CatalystService
)

class QuickML(Component):
    def __init__(self, app) -> None:
        self._app = app
        self._requester = AuthorizedHttpClient(self._app)

    def get_component_name(self) -> str:
        return Components.QUICK_ML

    def predict(
        self,
        end_point_key: str,
        input_data: Dict[str, Union[str, int]]
    ) -> Dict[str, Any]:
        """
        Deprecated. Use run_inference() instead.

        Args:
            end_point_key (str): The key of the QuickML endpoint to invoke.
            input_data (Dict[str, Union[str, int]]): The input data for the prediction.

        Returns:
            dict: The response JSON containing the inference result.
        """
        logging.warning("The 'predict' method is deprecated. Please use 'run_inference' instead.")

        return self.run_inference(end_point_key, input_data)

    def run_inference(
        self,
        end_point_key: str,
        input_data: Dict[str,Union[str, int]]
    ) -> Dict[str, Any]:
        """
        Run inference on a QuickML prediction endpoint.

        Args:
            end_point_key (str): The key of the QuickML endpoint to invoke.
            input_data (Dict[str, Union[str, int]]): The input data for the prediction.

        Returns:
            dict: The response JSON containing the inference result.
        """
        validator.is_non_empty_string(end_point_key, 'end_point_key', CatalystQuickMLError)
        validator.is_non_empty_dict(input_data, 'input_data', CatalystQuickMLError)
        req_json = {"data": input_data}
        resp = self._requester.request(
            method=RequestMethod.POST,
            path='/endpoints/predict',
            json=req_json,
            user=CredentialUser.ADMIN,
            catalyst_service=CatalystService.QUICK_ML,
            headers={
                'X-QUICKML-ENDPOINT-KEY': end_point_key
            }
        )
        return resp.response_json

    def generate_rag_response(
        self,
        end_point_key: str,
        query:str
    ) -> Dict[str, Any]:
        """
        Generate a RAG (Retrieval-Augmented Generation) response for a given query.

        Args:
            end_point_key (str): The key of the QuickML RAG endpoint to invoke.
            query (str): The query to generate a response for.

        Returns:
            dict: The response JSON containing the generated RAG response.
        """
        validator.is_non_empty_string(end_point_key, 'end_point_key', CatalystQuickMLError)
        validator.is_non_empty_string(query, 'query', CatalystQuickMLError)
        req_json = {"query": query}
        resp = self._requester.request(
            method=RequestMethod.POST,
            path='/genai/endpoints/rag/generate',
            json=req_json,
            user=CredentialUser.ADMIN,
            catalyst_service=CatalystService.QUICK_ML,
            headers={
                'X-QUICKML-ENDPOINT-KEY': end_point_key
            }
        )
        return resp.response_json

    def search_documents(
        self,
        end_point_key: str,
        query:str
    ) -> Dict[str, Any]:
        """
        Search documents indexed by a RAG endpoint for a given query.

        Args:
            end_point_key (str): The key of the QuickML RAG endpoint to invoke.
            query (str): The query to search documents for.

        Returns:
            dict: The response JSON containing the matching documents.
        """
        validator.is_non_empty_string(end_point_key, 'end_point_key', CatalystQuickMLError)
        validator.is_non_empty_string(query, 'query', CatalystQuickMLError)
        req_json = {"query": query}
        resp = self._requester.request(
            method=RequestMethod.POST,
            path='/genai/endpoints/rag/search',
            json=req_json,
            user=CredentialUser.ADMIN,
            catalyst_service=CatalystService.QUICK_ML,
            headers={
                'X-QUICKML-ENDPOINT-KEY': end_point_key
            }
        )
        return resp.response_json

    def ask_rag_agent(
        self,
        end_point_key: str,
        query:str
    ) -> Dict[str, Any]:
        """
        Ask the RAG agent a single, stateless question.

        Args:
            end_point_key (str): The key of the QuickML RAG agent endpoint to invoke.
            query (str): The query to ask the RAG agent.

        Returns:
            dict: The response JSON containing the RAG agent's answer.
        """
        validator.is_non_empty_string(end_point_key, 'end_point_key', CatalystQuickMLError)
        validator.is_non_empty_string(query, 'query', CatalystQuickMLError)
        req_json = {"query": query}
        resp = self._requester.request(
            method=RequestMethod.POST,
            path='/genai/endpoints/rag/agent',
            json=req_json,
            user=CredentialUser.ADMIN,
            catalyst_service=CatalystService.QUICK_ML,
            headers={
                'X-QUICKML-ENDPOINT-KEY': end_point_key
            }
        )
        return resp.response_json

    def converse_with_rag_agent(
        self,
        end_point_key: str,
        query:str,
        conversation_id:str="-1"
    ) -> Dict[str, Any]:
        """
        Converse with the RAG agent, maintaining conversation context across calls.

        Args:
            end_point_key (str): The key of the QuickML RAG agent endpoint to invoke.
            query (str): The query to send to the RAG agent.
            conversation_id (str, optional): The ID of an existing conversation to
                continue. Defaults to "-1", which starts a new conversation.

        Returns:
            dict: The response JSON containing the RAG agent's reply.
        """
        if not conversation_id:
            conversation_id = "-1"
        validator.is_non_empty_string(end_point_key, 'end_point_key', CatalystQuickMLError)
        validator.is_non_empty_string(query, 'query', CatalystQuickMLError)
        validator.is_non_empty_string(conversation_id, 'conversation_id', CatalystQuickMLError)
        req_json = {"query": query, "conversationId": conversation_id}
        resp = self._requester.request(
            method=RequestMethod.POST,
            path='/genai/endpoints/rag/agent/chat',
            json=req_json,
            user=CredentialUser.ADMIN,
            catalyst_service=CatalystService.QUICK_ML,
            headers={
                'X-QUICKML-ENDPOINT-KEY': end_point_key
            }
        )
        return resp.response_json

    def converse_with_llm(
        self,
        end_point_key: str,
        query:str,
        conversation_id:str="-1"
    ) -> Dict[str, Any]:
        """
        Converse with the LLM endpoint, maintaining conversation context across calls.

        Args:
            end_point_key (str): The key of the QuickML LLM endpoint to invoke.
            query (str): The prompt to send to the LLM.
            conversation_id (str, optional): The ID of an existing conversation to
                continue. Defaults to "-1", which starts a new conversation.

        Returns:
            dict: The response JSON containing the LLM's reply.
        """
        if not conversation_id:
            conversation_id = "-1"
        validator.is_non_empty_string(end_point_key, 'end_point_key', CatalystQuickMLError)
        validator.is_non_empty_string(query, 'query', CatalystQuickMLError)
        validator.is_non_empty_string(conversation_id, 'conversation_id', CatalystQuickMLError)
        req_json = {"prompt": query, "conversationId": conversation_id}
        resp = self._requester.request(
            method=RequestMethod.POST,
            path='/genai/endpoints/glm-flash-47/chat',
            json=req_json,
            user=CredentialUser.ADMIN,
            catalyst_service=CatalystService.QUICK_ML,
            headers={
                'X-QUICKML-ENDPOINT-KEY': end_point_key
            }
        )
        return resp.response_json

    def ask_llm(
        self,
        end_point_key: str,
        query:str
    ) -> Dict[str, Any]:
        """
        Ask the LLM a single, stateless prompt.

        Args:
            end_point_key (str): The key of the QuickML LLM endpoint to invoke.
            query (str): The prompt to send to the LLM.

        Returns:
            dict: The response JSON containing the LLM's generated response.
        """
        validator.is_non_empty_string(end_point_key, 'end_point_key', CatalystQuickMLError)
        validator.is_non_empty_string(query, 'query', CatalystQuickMLError)
        req_json = {"prompt": query}
        resp = self._requester.request(
            method=RequestMethod.POST,
            path='/genai/endpoints/glm-flash-47/generate',
            json=req_json,
            user=CredentialUser.ADMIN,
            catalyst_service=CatalystService.QUICK_ML,
            headers={
                'X-QUICKML-ENDPOINT-KEY': end_point_key
            }
        )
        return resp.response_json

    def analyze_image(
    self,
    end_point_key: str,
    image_file: BinaryIO,
    prompt: str
) -> Dict[str, Any]:
        """
        Analyze an image using a QuickML vision (VLM) endpoint.

        Args:
            end_point_key (str): The key of the QuickML VLM endpoint to invoke.
            image_file (BinaryIO): A binary file-like object (e.g. a file opened in
                'rb' mode or an io.BytesIO) containing the image to analyze.
            prompt (str): The prompt describing the analysis to perform on the image.

        Returns:
            dict: The response JSON containing the analysis result.
        """
        validator.is_non_empty_string(
            end_point_key,
            "end_point_key",
            CatalystQuickMLError
        )
        validator.is_non_empty_string(
            prompt,
            "prompt",
            CatalystQuickMLError
        )

        self._is_valid_file_type(image_file)

        data = {
            "prompt": prompt
        }

        resp = self._requester.request(
            method=RequestMethod.POST,
            path="/genai/endpoints/vlm/generate",
            files={
                "image_files": image_file
            },
            data=data,
            user=CredentialUser.ADMIN,
            catalyst_service=CatalystService.QUICK_ML,
            headers={
                "X-QUICKML-ENDPOINT-KEY": end_point_key
            }
        )

        return resp.response_json

    @staticmethod
    def _is_valid_file_type(file) -> None:
        """
        Validate that the given file object is a binary buffered stream
        (e.g. BufferedReader or BytesIO).

        Args:
            file: The file-like object to validate.

        Raises:
            CatalystQuickMLError: If the file is not a binary buffered stream.
        """
        if not isinstance(file, BufferedIOBase):
            raise CatalystQuickMLError(
                "Invalid-Argument",
                "File must be a binary file object (e.g. BufferedReader or BytesIO)"
            )
