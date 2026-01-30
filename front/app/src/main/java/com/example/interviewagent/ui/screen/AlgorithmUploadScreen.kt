package com.example.interviewagent.ui.screen

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import androidx.navigation.NavController
import kotlinx.coroutines.delay

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun AlgorithmUploadScreen(navController: NavController) {
    var remainingTime by remember { mutableStateOf(300) } // 5分钟倒计时
    var isCounting by remember { mutableStateOf(true) }

    LaunchedEffect(isCounting) {
        if (isCounting) {
            while (remainingTime > 0) {
                delay(1000L)
                remainingTime--
            }
        }
    }

    Scaffold(
        topBar = {
            CenterAlignedTopAppBar(
                title = { Text("算法题上传") },
                actions = {
                    if (isCounting) {
                        Box(
                            modifier = Modifier.padding(end = 16.dp),
                            contentAlignment = Alignment.Center
                        ) {
                            Text(
                                text = formatTime(remainingTime),
                                color = if (remainingTime < 60) Color.Red else Color.White
                            )
                        }
                    }
                }
            )
        }
    ) { padding ->
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(padding)
        ) {
            // 上半屏：题目区域
            Card(
                modifier = Modifier
                    .fillMaxWidth()
                    .weight(1f)
                    .padding(16.dp)
            ) {
                Column(
                    modifier = Modifier
                        .fillMaxSize()
                        .padding(24.dp),
                    verticalArrangement = Arrangement.Center
                ) {
                    Text(
                        text = "算法题目",
                        style = MaterialTheme.typography.titleLarge,
                        modifier = Modifier.padding(bottom = 16.dp)
                    )

                    Text(
                        text = "请实现一个快速排序算法，要求：\n\n" +
                                "1. 时间复杂度 O(n log n)\n" +
                                "2. 空间复杂度 O(log n)\n" +
                                "3. 包含稳定性分析\n\n" +
                                "请在纸上写出完整代码，包括注释和时间复杂度分析。",
                        style = MaterialTheme.typography.bodyLarge
                    )
                }
            }

            // 下半屏：上传区域
            Card(
                modifier = Modifier
                    .fillMaxWidth()
                    .weight(1f)
                    .padding(16.dp)
            ) {
                Column(
                    modifier = Modifier
                        .fillMaxSize()
                        .padding(32.dp),
                    horizontalAlignment = Alignment.CenterHorizontally,
                    verticalArrangement = Arrangement.Center
                ) {
                    // 相机图标
                    Box(
                        modifier = Modifier
                            .size(120.dp)
                            .background(
                                MaterialTheme.colorScheme.primaryContainer,
                                shape = androidx.compose.foundation.shape.CircleShape
                            ),
                        contentAlignment = Alignment.Center
                    ) {
                        Text("📷", style = MaterialTheme.typography.displayLarge)
                    }

                    Spacer(modifier = Modifier.height(24.dp))

                    Text(
                        text = "点击上传算法照片",
                        style = MaterialTheme.typography.titleMedium
                    )

                    Spacer(modifier = Modifier.height(8.dp))

                    Text(
                        text = "请确保照片清晰，代码完整可见",
                        style = MaterialTheme.typography.bodyMedium,
                        color = MaterialTheme.colorScheme.onSurfaceVariant
                    )

                    Spacer(modifier = Modifier.height(32.dp))

                    // 上传按钮
                    Button(
                        onClick = { /* 模拟上传照片 */ },
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Text("上传照片")
                    }

                    Spacer(modifier = Modifier.height(16.dp))

                    // 提交按钮
                    Button(
                        onClick = { navController.navigate("feedback/session_001") },
                        modifier = Modifier.fillMaxWidth(),
                        enabled = !isCounting
                    ) {
                        Text("提交答案")
                    }
                }
            }
        }
    }
}
