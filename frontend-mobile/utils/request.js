const BASE_URL = "http://127.0.0.1:8000/api/v1";

export const request = (url, method = "GET", data = null, token = "") =>
  new Promise((resolve, reject) => {
    uni.request({
      url: `${BASE_URL}${url}`,
      method,
      data,
      header: token ? { Authorization: `Bearer ${token}` } : {},
      success: (res) => resolve(res.data),
      fail: reject
    });
  });
