package com.example.interviewagent.ui.screen

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.unit.dp
import androidx.navigation.NavController

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun JobEditScreen(navController: NavController) {
    var jobTitle by remember { mutableStateOf("") }
    var company by remember { mutableStateOf("") }
    var description by remember { mutableStateOf("") }

    Scaffold(
        topBar = {
            CenterAlignedTopAppBar(
                title = { Text("编辑岗位") },
                actions = {
                    TextButton(onClick = { navController.popBackStack() }) {
                        Text("保存")
                    }
                }
            )
        }
    ) { padding ->
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(padding)
                .padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(24.dp)
        ) {
            // 职位名称
            OutlinedTextField(
                value = jobTitle,
                onValueChange = { jobTitle = it },
                label = { Text("职位名称") },
                modifier = Modifier.fillMaxWidth(),
                placeholder = { Text("例如：Android开发工程师") },
                keyboardOptions = KeyboardOptions(imeAction = ImeAction.Next)
            )

            // 目标公司
            OutlinedTextField(
                value = company,
                onValueChange = { company = it },
                label = { Text("目标公司") },
                modifier = Modifier.fillMaxWidth(),
                placeholder = { Text("例如：字节跳动") },
                keyboardOptions = KeyboardOptions(imeAction = ImeAction.Next)
            )

            // 岗位描述
            OutlinedTextField(
                value = description,
                onValueChange = { description = it },
                label = { Text("岗位描述") },
                modifier = Modifier
                    .fillMaxWidth()
                    .height(200.dp),
                placeholder = { Text("请详细描述岗位职责和要求...") },
                singleLine = false,
                maxLines = 8
            )

            Spacer(modifier = Modifier.height(32.dp))

            // 上传简历按钮
            Button(
                onClick = { /* 上传简历 */ },
                modifier = Modifier.fillMaxWidth()
            ) {
                Text("上传简历")
            }

            // 删除按钮（如果是编辑现有岗位）
            TextButton(
                onClick = { navController.popBackStack() },
                modifier = Modifier.fillMaxWidth()
            ) {
                Text("删除岗位", color = MaterialTheme.colorScheme.error)
            }
        }
    }
}