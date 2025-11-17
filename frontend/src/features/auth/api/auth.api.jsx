import { http } from "@/app/lib/http"; 

export async function loginUser(userId, password) {
  const formBody = new URLSearchParams({ username: userId, password });
  const { data } = await http.post("/auth/login", formBody, {
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
  });
  return { accessToken: data.jwtToken, userStatus: "active" };
}

export async function getTokenStatus() {
  await http.get("/auth/token/validate");
}

export async function resetUserPassword(newPassword) {
  const { userId } = JSON.parse(localStorage.getItem("authUser") || "{}");
  await http.put(`/auth/${encodeURIComponent(userId)}/password`, { password: newPassword });
}

export async function requestPasswordReset(email) {
  await http.post("/auth/request-password-reset", { email });
}

export async function resetPasswordWithToken(token, newPassword) {
  await http.post("/auth/reset-password", { token, new_password: newPassword });
}
