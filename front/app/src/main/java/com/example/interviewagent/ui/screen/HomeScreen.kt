package com.example.interviewagent.ui.screen

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import androidx.navigation.NavController

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun HomeScreen(navController: NavController) {
    var selectedMode by remember { mutableStateOf("practice") } // practice or real

    // 岗位数据
    val jobs = listOf(
        "请选择岗位",
        "Android开发工程师 - 字节跳动",
        "iOS开发工程师 - 腾讯",
        "前端开发工程师 - 阿里巴巴",
        "Java开发工程师 - 美团",
        "Python开发工程师 - 百度"
    )
    var selectedJob by remember { mutableStateOf(jobs[0]) }

    var interviewType by remember { mutableStateOf("语音") } // 语音 or 视频
    var pressureMode by remember { mutableStateOf("正常") } // 温柔, 正常, 压力
    var language by remember { mutableStateOf("中文") } // 中文 or 英文

    Scaffold(
        topBar = {
            CenterAlignedTopAppBar(title = { Text("AI面试练习") })
        }
    ) { padding ->
        LazyColumn(
            modifier = Modifier
                .fillMaxSize()
                .padding(padding)
                .padding(horizontal = 16.dp),
            verticalArrangement = Arrangement.spacedBy(24.dp)
        ) {
            item {
                Text("面试模式", style = MaterialTheme.typography.titleLarge)
                Spacer(modifier = Modifier.height(8.dp))

                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(16.dp)
                ) {
                    // 练习模式卡片
                    Card(
                        modifier = Modifier
                            .weight(1f)
                            .height(120.dp),
                        colors = CardDefaults.cardColors(
                            containerColor = if (selectedMode == "practice") MaterialTheme.colorScheme.primaryContainer
                            else MaterialTheme.colorScheme.surfaceVariant
                        ),
                        elevation = CardDefaults.cardElevation(
                            defaultElevation = if (selectedMode == "practice") 8.dp else 2.dp
                        ),
                        onClick = { selectedMode = "practice" }
                    ) {
                        Column(
                            modifier = Modifier.padding(16.dp),
                            verticalArrangement = Arrangement.Center,
                            horizontalAlignment = Alignment.CenterHorizontally
                        ) {
                            Text(
                                text = "练习模式",
                                style = MaterialTheme.typography.titleMedium,
                                color = if (selectedMode == "practice") MaterialTheme.colorScheme.primary
                                else MaterialTheme.colorScheme.onSurface
                            )
                            Spacer(modifier = Modifier.height(8.dp))
                            Text(
                                text = "无压力练习，随时暂停",
                                style = MaterialTheme.typography.bodySmall,
                                color = MaterialTheme.colorScheme.onSurfaceVariant
                            )
                        }
                    }

                    // 全真模式卡片
                    Card(
                        modifier = Modifier
                            .weight(1f)
                            .height(120.dp),
                        colors = CardDefaults.cardColors(
                            containerColor = if (selectedMode == "real") MaterialTheme.colorScheme.primaryContainer
                            else MaterialTheme.colorScheme.surfaceVariant
                        ),
                        elevation = CardDefaults.cardElevation(
                            defaultElevation = if (selectedMode == "real") 8.dp else 2.dp
                        ),
                        onClick = { selectedMode = "real" }
                    ) {
                        Column(
                            modifier = Modifier.padding(16.dp),
                            verticalArrangement = Arrangement.Center,
                            horizontalAlignment = Alignment.CenterHorizontally
                        ) {
                            Text(
                                text = "全真模式",
                                style = MaterialTheme.typography.titleMedium,
                                color = if (selectedMode == "real") MaterialTheme.colorScheme.primary
                                else MaterialTheme.colorScheme.onSurface
                            )
                            Spacer(modifier = Modifier.height(8.dp))
                            Text(
                                text = "模拟真实面试环境",
                                style = MaterialTheme.typography.bodySmall,
                                color = MaterialTheme.colorScheme.onSurfaceVariant
                            )
                        }
                    }
                }
            }

            item {
                // 岗位选择 - 使用下拉框
                Column {
                    Text("面试岗位", style = MaterialTheme.typography.titleMedium)
                    Spacer(modifier = Modifier.height(8.dp))

                    // 下拉选择框
                    var expanded by remember { mutableStateOf(false) }

                    ExposedDropdownMenuBox(
                        expanded = expanded,
                        onExpandedChange = { expanded = !expanded }
                    ) {
                        TextField(
                            modifier = Modifier
                                .fillMaxWidth()
                                .menuAnchor(),
                            readOnly = true,
                            value = selectedJob,
                            onValueChange = {},
                            label = { Text("选择岗位") },
                            trailingIcon = {
                                ExposedDropdownMenuDefaults.TrailingIcon(expanded = expanded)
                            },
                            colors = ExposedDropdownMenuDefaults.textFieldColors()
                        )

                        ExposedDropdownMenu(
                            expanded = expanded,
                            onDismissRequest = { expanded = false }
                        ) {
                            jobs.forEach { job ->
                                DropdownMenuItem(
                                    text = { Text(job) },
                                    onClick = {
                                        selectedJob = job
                                        expanded = false
                                    }
                                )
                            }
                        }
                    }
                }
            }

            item {
                // 面试类型 - 使用单选按钮
                Column {
                    Text("面试类型", style = MaterialTheme.typography.titleMedium)
                    Spacer(modifier = Modifier.height(8.dp))

                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceBetween
                    ) {
                        // 语音面试选项
                        FilterChip(
                            selected = interviewType == "语音",
                            onClick = { interviewType = "语音" },
                            label = { Text("语音面试") },
                            modifier = Modifier.weight(1f)
                        )

                        Spacer(modifier = Modifier.width(8.dp))

                        // 视频面试选项
                        FilterChip(
                            selected = interviewType == "视频",
                            onClick = { interviewType = "视频" },
                            label = { Text("视频面试") },
                            modifier = Modifier.weight(1f)
                        )
                    }
                }
            }

            item {
                // 压力模式 - 使用单选按钮
                Column {
                    Text("压力模式", style = MaterialTheme.typography.titleMedium)
                    Spacer(modifier = Modifier.height(8.dp))

                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceBetween
                    ) {
                        FilterChip(
                            selected = pressureMode == "温柔",
                            onClick = { pressureMode = "温柔" },
                            label = { Text("温柔模式") },
                            modifier = Modifier.weight(1f)
                        )

                        Spacer(modifier = Modifier.width(8.dp))

                        FilterChip(
                            selected = pressureMode == "正常",
                            onClick = { pressureMode = "正常" },
                            label = { Text("正常模式") },
                            modifier = Modifier.weight(1f)
                        )

                        Spacer(modifier = Modifier.width(8.dp))

                        FilterChip(
                            selected = pressureMode == "压力",
                            onClick = { pressureMode = "压力" },
                            label = { Text("压力模式") },
                            modifier = Modifier.weight(1f)
                        )
                    }
                }
            }

            item {
                // 面试语言 - 使用单选按钮
                Column {
                    Text("面试语言", style = MaterialTheme.typography.titleMedium)
                    Spacer(modifier = Modifier.height(8.dp))

                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceBetween
                    ) {
                        FilterChip(
                            selected = language == "中文",
                            onClick = { language = "中文" },
                            label = { Text("中文面试") },
                            modifier = Modifier.weight(1f)
                        )

                        Spacer(modifier = Modifier.width(8.dp))

                        FilterChip(
                            selected = language == "英文",
                            onClick = { language = "英文" },
                            label = { Text("英文面试") },
                            modifier = Modifier.weight(1f)
                        )
                    }
                }
            }

            item {
                Spacer(modifier = Modifier.height(32.dp))

                // 开始面试按钮
                Button(
                    onClick = {
                        if (selectedJob != jobs[0]) {
                            if (interviewType == "语音") {
                                navController.navigate("voice_interview")
                            } else {
                                navController.navigate("video_interview")
                            }
                        }
                    },
                    modifier = Modifier.fillMaxWidth(),
                    enabled = selectedJob != jobs[0]
                ) {
                    Text("开始面试", style = MaterialTheme.typography.titleMedium)
                }

                // 如果未选择岗位，显示提示
                if (selectedJob == jobs[0]) {
                    Spacer(modifier = Modifier.height(8.dp))
                    Text(
                        text = "请先选择面试岗位",
                        color = Color.Red,
                        style = MaterialTheme.typography.bodySmall,
                        modifier = Modifier.padding(horizontal = 8.dp)
                    )
                }
            }

            item {
                // 显示当前选择的配置
                Card(
                    modifier = Modifier.fillMaxWidth(),
                    colors = CardDefaults.cardColors(
                        containerColor = MaterialTheme.colorScheme.surfaceVariant
                    )
                ) {
                    Column(
                        modifier = Modifier.padding(16.dp)
                    ) {
                        Text(
                            text = "当前配置",
                            style = MaterialTheme.typography.titleMedium,
                            modifier = Modifier.padding(bottom = 8.dp)
                        )

                        ConfigItem("模式", if (selectedMode == "practice") "练习模式" else "全真模式")
                        ConfigItem("岗位", selectedJob)
                        ConfigItem("类型", "${interviewType}面试")
                        ConfigItem("压力", "${pressureMode}模式")
                        ConfigItem("语言", language)
                    }
                }
            }
        }
    }
}

@Composable
fun ConfigItem(label: String, value: String) {
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .padding(vertical = 4.dp),
        horizontalArrangement = Arrangement.SpaceBetween
    ) {
        Text("$label：", style = MaterialTheme.typography.bodyMedium)
        Text(value, style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.primary)
    }
}