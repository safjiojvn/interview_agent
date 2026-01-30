package com.example.interviewagent.ui.screen

import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import androidx.navigation.NavController
import com.example.interviewagent.model.MockData
import kotlinx.coroutines.delay

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun VoiceInterviewScreen(navController: NavController) {
    val questions = MockData.questions
    var currentQuestionIndex by remember { mutableStateOf(0) }
    var isRecording by remember { mutableStateOf(false) }

    Scaffold(
        topBar = {
            CenterAlignedTopAppBar(title = { Text("语音面试") })
        }
    ) { padding ->
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(padding)
                .padding(16.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.SpaceBetween
        ) {
            // 问题显示
            Card(
                modifier = Modifier
                    .fillMaxWidth()
                    .height(200.dp)
            ) {
                Column(
                    modifier = Modifier
                        .fillMaxSize()
                        .padding(16.dp),
                    verticalArrangement = Arrangement.Center,
                    horizontalAlignment = Alignment.CenterHorizontally
                ) {
                    Text(
                        text = "问题 ${currentQuestionIndex + 1}/${questions.size}",
                        style = MaterialTheme.typography.titleMedium
                    )
                    Spacer(modifier = Modifier.height(16.dp))
                    Text(
                        text = questions[currentQuestionIndex].content,
                        style = MaterialTheme.typography.bodyLarge
                    )

                    // 检查是否为算法题
                    if (questions[currentQuestionIndex].type == "算法") {
                        Spacer(modifier = Modifier.height(16.dp))
                        Text(
                            text = "⚠️ 本题需要上传算法照片",
                            color = Color.Red,
                            style = MaterialTheme.typography.bodyMedium
                        )
                    }
                }
            }

            Spacer(modifier = Modifier.height(32.dp))

            // 语音控制 - 使用文字按钮
            Button(
                onClick = { isRecording = !isRecording },
                modifier = Modifier
                    .size(100.dp)
                    .padding(8.dp),
                colors = ButtonDefaults.buttonColors(
                    containerColor = if (isRecording) Color.Red else MaterialTheme.colorScheme.primary
                )
            ) {
                Text(
                    text = if (isRecording) "停止" else "录音",
                    style = MaterialTheme.typography.titleLarge
                )
            }

            Text(
                text = if (isRecording) "正在录音... 点击停止" else "点击开始录音",
                style = MaterialTheme.typography.bodyMedium
            )

            Spacer(modifier = Modifier.height(32.dp))

            // 上传照片按钮（算法题时显示）
            if (questions[currentQuestionIndex].type == "算法") {
                Button(
                    onClick = { navController.navigate("algorithm") },
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Text("上传算法照片")
                }
                Spacer(modifier = Modifier.height(8.dp))
            }

            // 控制按钮
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                Button(
                    onClick = {
                        if (currentQuestionIndex > 0) currentQuestionIndex--
                    },
                    enabled = currentQuestionIndex > 0
                ) {
                    Text("上一题")
                }

                Button(
                    onClick = {
                        if (currentQuestionIndex < questions.size - 1) {
                            currentQuestionIndex++
                        } else {
                            navController.navigate("feedback/session_001")
                        }
                    }
                ) {
                    Text(if (currentQuestionIndex < questions.size - 1) "下一题" else "完成面试")
                }
            }
        }
    }
}