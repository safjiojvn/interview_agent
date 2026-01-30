package com.example.interviewagent.ui.screen

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Add
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import androidx.navigation.NavController

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun JobManagementScreen(navController: NavController) {
    // 模拟岗位数据
    val jobs = listOf(
        JobItem("job_001", "Android开发工程师", "字节跳动"),
        JobItem("job_002", "iOS开发工程师", "腾讯"),
        JobItem("job_003", "前端开发工程师", "阿里巴巴")
    )

    Scaffold(
        topBar = {
            CenterAlignedTopAppBar(
                title = { Text("岗位管理") },
                actions = {
                    IconButton(onClick = {
                        // 新增岗位
                        navController.navigate("job_edit/new")
                    }) {
                        Icon(Icons.Default.Add, contentDescription = "添加岗位")
                    }
                }
            )
        },
        floatingActionButton = {
            FloatingActionButton(
                onClick = { navController.navigate("job_edit/new") }
            ) {
                Icon(Icons.Default.Add, contentDescription = "新增岗位")
            }
        }
    ) { padding ->
        LazyColumn(
            modifier = Modifier
                .fillMaxSize()
                .padding(padding),
            verticalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            if (jobs.isEmpty()) {
                item {
                    Box(
                        modifier = Modifier
                            .fillMaxSize()
                            .padding(32.dp),
                        contentAlignment = Alignment.Center
                    ) {
                        Column(
                            horizontalAlignment = Alignment.CenterHorizontally,
                            verticalArrangement = Arrangement.spacedBy(16.dp)
                        ) {
                            Text("📝", style = MaterialTheme.typography.displayLarge)
                            Text("暂无岗位", style = MaterialTheme.typography.titleMedium)
                            Text("点击右上角添加第一个岗位",
                                style = MaterialTheme.typography.bodyMedium)
                        }
                    }
                }
            } else {
                items(jobs.size) { index ->
                    JobCard(
                        job = jobs[index],
                        onClick = { jobId ->
                            navController.navigate("job_edit/$jobId")
                        }
                    )
                }
            }
        }
    }
}

data class JobItem(
    val id: String,
    val title: String,
    val company: String
)

@Composable
fun JobCard(
    job: JobItem,
    onClick: (String) -> Unit
) {
    Card(
        modifier = Modifier
            .fillMaxWidth()
            .padding(horizontal = 16.dp, vertical = 4.dp),
        onClick = { onClick(job.id) }
    ) {
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(16.dp),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically
        ) {
            Column {
                Text(job.title, style = MaterialTheme.typography.titleMedium)
                Text(job.company, style = MaterialTheme.typography.bodyMedium,
                    color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
            Text("›", style = MaterialTheme.typography.headlineMedium,
                color = Color.Gray)
        }
    }
}