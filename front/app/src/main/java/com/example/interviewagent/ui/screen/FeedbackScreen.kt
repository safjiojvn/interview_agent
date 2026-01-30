package com.example.interviewagent.ui.screen

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Check
import androidx.compose.material.icons.filled.Star
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.nativeCanvas
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.navigation.NavController
import com.example.interviewagent.model.MockData
import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.sin

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun FeedbackScreen(navController: NavController) {
    val feedback = MockData.feedback

    Scaffold(
        topBar = {
            CenterAlignedTopAppBar(title = { Text("面试反馈") })
        },
        bottomBar = {
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(16.dp),
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                Button(
                    onClick = { navController.navigate("profile") },
                    modifier = Modifier.weight(1f)
                ) {
                    Text("返回首页")
                }

                Spacer(modifier = Modifier.width(16.dp))

                Button(
                    onClick = { navController.navigate("interview_setting") },
                    modifier = Modifier.weight(1f)
                ) {
                    Text("再次练习")
                }
            }
        }
    ) { padding ->
        LazyColumn(
            modifier = Modifier
                .fillMaxSize()
                .padding(padding),
            verticalArrangement = Arrangement.spacedBy(24.dp)
        ) {
            item {
                // 总体评分
                Card(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(horizontal = 16.dp)
                ) {
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(16.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.SpaceBetween
                    ) {
                        Column {
                            Text("总体评分", style = MaterialTheme.typography.titleMedium)
                            Row(verticalAlignment = Alignment.Bottom) {
                                Text(
                                    text = feedback.score.toString(),
                                    style = MaterialTheme.typography.displayLarge
                                )
                                Text(
                                    text = "/10",
                                    style = MaterialTheme.typography.titleLarge
                                )
                            }
                        }
                        Icon(Icons.Default.Star, contentDescription = "Star", tint = Color.Yellow)
                    }
                }
            }

            item {
                // 雷达图
                Card(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(horizontal = 16.dp)
                ) {
                    Column(
                        modifier = Modifier.padding(16.dp),
                        horizontalAlignment = Alignment.CenterHorizontally
                    ) {
                        Text("多维能力分析", style = MaterialTheme.typography.titleMedium)
                        Spacer(modifier = Modifier.height(16.dp))

                        // 简化版雷达图
                        Box(
                            modifier = Modifier
                                .size(250.dp)
                                .padding(16.dp)
                        ) {
                            RadarChart(scores = feedback.radarScores)
                        }
                    }
                }
            }

            item {
                // 岗位匹配度
                Card(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(horizontal = 16.dp)
                ) {
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(16.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.SpaceBetween
                    ) {
                        Column {
                            Text(
                                "与岗位要求匹配度",
                                style = MaterialTheme.typography.titleMedium
                            )
                            Spacer(modifier = Modifier.height(4.dp))
                            Text(
                                "${feedback.jobMatch}%",
                                style = MaterialTheme.typography.headlineMedium,
                                fontWeight = FontWeight.Bold
                            )
                        }

                        // 进度条
                        Box(
                            modifier = Modifier
                                .size(60.dp)
                                .padding(8.dp)
                        ) {
                            Canvas(modifier = Modifier.fillMaxSize()) {
                                val strokeWidth = 8.dp.toPx()
                                val radius = size.minDimension / 2 - strokeWidth / 2

                                // 背景
                                drawCircle(
                                    color = Color.LightGray,
                                    radius = radius,
                                    style = Stroke(strokeWidth)
                                )

                                // 进度
                                drawArc(
                                    color = Color.Blue,
                                    startAngle = -90f,
                                    sweepAngle = feedback.jobMatch * 3.6f,
                                    useCenter = false,
                                    style = Stroke(strokeWidth)
                                )
                            }
                        }
                    }
                }
            }

            item {
                // 问题分析
                Card(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(horizontal = 16.dp)
                ) {
                    Column(
                        modifier = Modifier.padding(16.dp)
                    ) {
                        Text("问题分析与复盘", style = MaterialTheme.typography.titleMedium)
                        Spacer(modifier = Modifier.height(8.dp))

                        feedback.analysis.forEachIndexed { index, analysis ->
                            Row(
                                modifier = Modifier.padding(vertical = 8.dp),
                                verticalAlignment = Alignment.Top
                            ) {
                                Text(
                                    text = "${index + 1}.",
                                    modifier = Modifier.padding(end = 8.dp)
                                )
                                Text(analysis)
                            }
                        }
                    }
                }
            }

            item {
                // 简历建议
                Card(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(horizontal = 16.dp)
                ) {
                    Column(
                        modifier = Modifier.padding(16.dp)
                    ) {
                        Text("简历修改建议", style = MaterialTheme.typography.titleMedium)
                        Spacer(modifier = Modifier.height(8.dp))

                        feedback.suggestions.forEachIndexed { index, suggestion ->
                            Row(
                                modifier = Modifier.padding(vertical = 8.dp),
                                verticalAlignment = Alignment.Top
                            ) {
                                Icon(
                                    Icons.Default.Check,
                                    contentDescription = null,
                                    tint = MaterialTheme.colorScheme.primary,
                                    modifier = Modifier.padding(end = 8.dp)
                                )
                                Text(suggestion)
                            }
                        }
                    }
                }
            }

            item { Spacer(modifier = Modifier.height(32.dp)) }
        }
    }
}

@Composable
fun RadarChart(scores: Map<String, Float>) {
    Canvas(modifier = Modifier.fillMaxSize()) {
        val center = Offset(size.width / 2, size.height / 2)
        val radius = size.minDimension / 3
        val sides = scores.size
        val angleStep = 2 * PI.toFloat() / sides

        // 绘制网格
        for (level in 1..3) {
            val levelRadius = radius * level / 3
            val points = (0 until sides).map { i ->
                val angle = i * angleStep
                Offset(
                    center.x + levelRadius * sin(angle),
                    center.y - levelRadius * cos(angle)
                )
            }

            // 绘制多边形 - 使用 Canvas API 绘制线段
            for (i in points.indices) {
                val start = points[i]
                val end = points[(i + 1) % sides]
                drawLine(
                    color = Color.LightGray,
                    start = start,
                    end = end,
                    strokeWidth = 1.dp.toPx()
                )
            }
        }

        // 绘制轴线
        scores.keys.forEachIndexed { i, _ ->
            val angle = i * angleStep
            val end = Offset(
                center.x + radius * sin(angle),
                center.y - radius * cos(angle)
            )

            drawLine(
                color = Color.LightGray,
                start = center,
                end = end,
                strokeWidth = 1.dp.toPx()
            )
        }

        // 绘制数据区域
        val dataPoints = scores.values.mapIndexed { i, score ->
            val angle = i * angleStep
            val pointRadius = radius * (score / 10f)
            Offset(
                center.x + pointRadius * sin(angle),
                center.y - pointRadius * cos(angle)
            )
        }

        // 绘制数据区域多边形
        val path = Path().apply {
            if (dataPoints.isNotEmpty()) {
                moveTo(dataPoints[0].x, dataPoints[0].y)
                for (i in 1 until dataPoints.size) {
                    lineTo(dataPoints[i].x, dataPoints[i].y)
                }
                close()
            }
        }

        drawPath(
            path = path,
            color = Color.Red,
            style = Stroke(width = 2.dp.toPx())
        )

        // 绘制数据点
        dataPoints.forEach { point ->
            drawCircle(
                color = Color.Yellow,
                center = point,
                radius = 4.dp.toPx()
            )
        }

        // 绘制标签（简化版）
        scores.keys.forEachIndexed { i, label ->
            val angle = i * angleStep
            val labelRadius = radius + 30.dp.toPx()
            val labelPos = Offset(
                center.x + labelRadius * sin(angle),
                center.y - labelRadius * cos(angle)
            )

            // 使用 Canvas 绘制文字
            drawContext.canvas.nativeCanvas.drawText(
                label,
                labelPos.x,
                labelPos.y,
                android.graphics.Paint().apply {
                    color = android.graphics.Color.BLACK
                    textSize = 14.sp.toPx()
                    textAlign = android.graphics.Paint.Align.CENTER
                    isAntiAlias = true
                }
            )
        }
    }
}