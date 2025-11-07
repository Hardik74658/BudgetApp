import axios from "axios";

const API_BASE = process.env.REACT_APP_BACKEND_URL;
const instance = axios.create({ baseURL: `${API_BASE}/api` });

instance.interceptors.request.use((config) => {
  const token = localStorage.getItem("pb_access_token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

let isRefreshing = false;
let queue = [];

instance.interceptors.response.use(
  (r) => r,
  async (error) => {
    const original = error.config;
    if (error.response && error.response.status === 401 && !original._retry) {
      if (isRefreshing) {
        return new Promise((resolve, reject) => {
          queue.push({ resolve, reject });
        })
          .then((token) => {
            original.headers.Authorization = `Bearer ${token}`;
            return instance.request(original);
          })
          .catch(Promise.reject);
      }
      original._retry = true;
      isRefreshing = true;
      try {
        const refresh_token = localStorage.getItem("pb_refresh_token");
        const { data } = await axios.post(`${API_BASE}/api/auth/refresh`, { refresh_token });
        localStorage.setItem("pb_access_token", data.access_token);
        localStorage.setItem("pb_refresh_token", data.refresh_token);
        instance.defaults.headers.common.Authorization = `Bearer ${data.access_token}`;
        queue.forEach((p) => p.resolve(data.access_token));
        queue = [];
        return instance.request(original);
      } catch (err) {
        queue.forEach((p) => p.reject(err));
        queue = [];
        localStorage.removeItem("pb_access_token");
        localStorage.removeItem("pb_refresh_token");
        window.location.href = "/auth/login";
        return Promise.reject(err);
      } finally {
        isRefreshing = false;
      }
    }
    return Promise.reject(error);
  },
);

export default instance;
