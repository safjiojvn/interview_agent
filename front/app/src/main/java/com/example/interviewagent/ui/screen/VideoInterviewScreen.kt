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
fun VideoInterviewScreen(navController: NavController) {
    val questions = MockData.questions
    var currentQuestionIndex by remember { mutableStateOf(0) }
    var isAnswering by remember { mutableStateOf(false) }
    var remainingTime by remember { mutableStateOf(180) } // 3分钟

    LaunchedEffect(isAnswering) {
        if (isAnswering) {
            while (remainingTime > 0) {
                delay(1000L)
                remainingTime--
            }
            isAnswering = false
        }
    }

    Scaffold(
        topBar = {
            CenterAlignedTopAppBar(
                title = { Text("视频面试") },
                actions = {
                    if (isAnswering) {
                        Box(
                            modifier = Modifier
                                .padding(end = 16.dp)
                                .size(40.dp),
                            contentAlignment = Alignment.Center
                        ) {
                            Text(
                                text = formatTime(remainingTime),
                                color = if (remainingTime < 30) Color.Red else Color.White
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
            // AI面试官区域（上半屏）
            Card(
                modifier = Modifier
                    .fillMaxWidth()
                    .weight(1f)
                    .padding(8.dp)
            ) {
                Box(
                    modifier = Modifier.fillMaxSize(),
                    contentAlignment = Alignment.Center
                ) {
                    Column(
                        horizontalAlignment = Alignment.CenterHorizontally
                    ) {
                        Text("🤖", style = MaterialTheme.typography.displayLarge)
                        Spacer(modifier = Modifier.height(16.dp))
                        Text("AI面试官", style = MaterialTheme.typography.titleLarge)
                    }
                }
            }

            // 问题和回答区域（下半屏）
            Card(
                modifier = Modifier
                    .fillMaxWidth()
                    .weight(1f)
                    .padding(8.dp)
            ) {
                Column(
                    modifier = Modifier
                        .fillMaxSize()
                        .padding(16.dp),
                    horizontalAlignment = Alignment.CenterHorizontally,
                    verticalArrangement = Arrangement.SpaceBetween
                ) {
                    // 问题显示
                    Column(
                        horizontalAlignment = Alignment.CenterHorizontally
                    ) {
                        Text(
                            text = "问题 ${currentQuestionIndex + 1}/${questions.size}",
                            style = MaterialTheme.typography.titleMedium
                        )
                        Spacer(modifier = Modifier.height(8.dp))
                        Text(
                            text = questions[currentQuestionIndex].content,
                            style = MaterialTheme.typography.bodyLarge
                        )

                        if (questions[currentQuestionIndex].type == "算法") {
                            Spacer(modifier = Modifier.height(16.dp))
                            Button(
                                onClick = { navController.navigate("algorithm") }
                            ) {
                                Text("上传算法照片")
                            }
                        }
                    }

                    // 视频区域
                    Card(
                        modifier = Modifier
                            .fillMaxWidth()
                            .height(150.dp),
                        colors = CardDefaults.cardColors(
                            containerColor = Color.Gray.copy(alpha = 0.2f)
                        )
                    ) {
                        Box(
                            modifier = Modifier.fillMaxSize(),
                            contentAlignment = Alignment.Center
                        ) {
                            Text("你的视频画面", style = MaterialTheme.typography.bodyMedium)
                        }
                    }

                    // 控制按钮
                    Button(
                        onClick = {
                            if (!isAnswering) {
                                isAnswering = true
                                remainingTime = 180
                            }
                        },
                        enabled = !isAnswering,
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Text(if (isAnswering) "正在回答..." else "开始回答")
                    }

                    // 导航按钮
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceBetween
                    ) {
                        Button(
                            onClick = {
                                if (currentQuestionIndex > 0) currentQuestionIndex--
                            },
                            enabled = currentQuestionIndex > 0 && !isAnswering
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
                            },
                            enabled = !isAnswering
                        ) {
                            Text(if (currentQuestionIndex < questions.size - 1) "下一题" else "完成")
                        }
                    }
                }
            }
        }
    }
}

fun formatTime(seconds: Int): String {
    val minutes = seconds / 60
    val secs = seconds % 60
    return String.format("%02d:%02d", minutes, secs)
}