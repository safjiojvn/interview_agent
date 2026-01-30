package com.example.interviewagent.model

data class User(
    val id: String = "user_001",
    val name: String = "张三",
    val email: String = "zhangsan@email.com",
    val phone: String = "13800138000"
)

data class Job(
    val id: String = "job_001",
    val title: String = "Android开发工程师",
    val company: String = "字节跳动",
    val description: String = "负责Android客户端开发..."
)

data class InterviewSetting(
    val jobId: String = "job_001",
    val mode: String = "练习模式", // 练习/全真
    val pressureLevel: String = "正常", // 温柔/正常/压力
    val language: String = "中文",
    val type: String = "语音" // 语音/视频
)

data class Question(
    val id: String,
    val content: String,
    val type: String // 普通/算法
)

data class Feedback(
    val score: Float = 8.5f,
    val radarScores: Map<String, Float> = mapOf(
        "技术能力" to 8.0f,
        "沟通表达" to 8.5f,
        "逻辑思维" to 9.0f,
        "问题解决" to 8.0f,
        "团队协作" to 8.5f
    ),
    val jobMatch: Float = 85f,
    val analysis: List<String> = listOf(
        "第一题回答较好，展现了扎实的技术基础",
        "第二题算法分析可以更深入"
    ),
    val suggestions: List<String> = listOf(
        "建议在简历中增加项目架构设计经验",
        "可补充单元测试相关技能"
    )
)

// 模拟数据
object MockData {
    val currentUser = User()
    val jobs = listOf(
        Job(id = "job_001", title = "Android开发工程师", company = "字节跳动"),
        Job(id = "job_002", title = "iOS开发工程师", company = "腾讯"),
        Job(id = "job_003", title = "前端开发工程师", company = "阿里巴巴")
    )
    val interviewSetting = InterviewSetting()
    val questions = listOf(
        Question(id = "q1", content = "请介绍一下你对MVVM架构的理解", type = "普通"),
        Question(id = "q2", content = "实现一个快速排序算法", type = "算法")
    )
    val feedback = Feedback()
}