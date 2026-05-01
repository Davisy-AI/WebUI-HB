<template>
  <view>
    <input v-model="username" placeholder="username" />
    <input v-model="password" password placeholder="password" />
    <button @click="register">注册</button>
    <button @click="login">登录</button>
    <text>{{ message }}</text>
  </view>
</template>

<script setup>
import { ref } from "vue";
import { request } from "../../utils/request";

const username = ref("");
const password = ref("");
const message = ref("");

const register = async () => {
  await request("/auth/register", "POST", { username: username.value, password: password.value });
  message.value = "注册成功，待审核";
};

const login = async () => {
  const data = await request("/auth/login", "POST", { username: username.value, password: password.value });
  uni.setStorageSync("access_token", data.access_token);
  uni.navigateTo({ url: "/pages/upload/upload" });
};
</script>
