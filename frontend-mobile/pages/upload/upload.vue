<template>
  <view>
    <button @click="pickImage">选择图片并上传</button>
    <text>{{ message }}</text>
  </view>
</template>

<script setup>
import { ref } from "vue";

const message = ref("");

const pickImage = () => {
  const token = uni.getStorageSync("access_token");
  uni.chooseImage({
    count: 1,
    success: (res) => {
      const filePath = res.tempFilePaths[0];
      uni.uploadFile({
        url: "http://127.0.0.1:8000/api/v1/images/upload",
        filePath,
        name: "file",
        header: { Authorization: `Bearer ${token}` },
        success: () => {
          message.value = "上传成功";
        }
      });
    }
  });
};
</script>
