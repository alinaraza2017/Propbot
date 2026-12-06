import axios from "axios";

import { ApiError } from "@/api/ApiError";

const API_BASE_URL = "/api";
const NETWORK_ERROR_MESSAGE = "The PropBot server could not be reached. Check your connection and try again.";

/**
 * Base class of every resource API: wraps Axios, attaches the bearer token and turns failures
 * into ApiError objects with the server's `detail` text (FR-13.4).
 */
export class ApiClient {
  /**
   * @param {{ token: () => string|null, onUnauthorized: () => void }} session in-memory session of the signed-in user
   */
  constructor(session) {
    this._session = session;
    this._http = axios.create({ baseURL: API_BASE_URL });
    this._http.interceptors.request.use((config) => this._withToken(config));
  }

  /** Sends a GET request and returns the response body. */
  _get(path, params) {
    return this._send({ method: "get", url: path, params });
  }

  /** Sends a JSON POST request and returns the response body. */
  _post(path, body) {
    return this._send({ method: "post", url: path, data: body });
  }

  /** Sends a JSON PUT request and returns the response body. */
  _put(path, body) {
    return this._send({ method: "put", url: path, data: body });
  }

  /** Sends a DELETE request and returns the response body. */
  _delete(path) {
    return this._send({ method: "delete", url: path });
  }

  /** Sends a multipart POST request built from a plain object; File values become file parts. */
  _postForm(path, fields) {
    const form = new FormData();
    Object.entries(fields)
      .filter(([, value]) => value !== null && value !== undefined && value !== "")
      .forEach(([name, value]) => form.append(name, value));
    return this._send({ method: "post", url: path, data: form });
  }

  /** Downloads a file and returns it as a Blob (exports, vault files, logos). */
  _getBlob(path, params) {
    return this._send({ method: "get", url: path, params, responseType: "blob" });
  }

  _withToken(config) {
    const token = this._session.token();
    if (token) config.headers.Authorization = `Bearer ${token}`;
    return config;
  }

  async _send(config) {
    try {
      const response = await this._http.request(config);
      return response.data;
    } catch (error) {
      throw await this._translate(error);
    }
  }

  async _translate(error) {
    if (!error.response) return new ApiError(NETWORK_ERROR_MESSAGE, 0);
    const { status, data } = error.response;
    if (status === 401 && this._session.token()) this._session.onUnauthorized();
    const body = data instanceof Blob ? JSON.parse(await data.text()) : data;
    return new ApiError(ApiClient._detailText(body?.detail) || `Request failed (${status}).`, status);
  }

  static _detailText(detail) {
    if (Array.isArray(detail)) return detail.map((issue) => issue.msg).join(" ");
    return detail;
  }
}
