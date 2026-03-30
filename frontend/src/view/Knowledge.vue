<template>
  <MainLayout>
    <div class="knowledge-page app-page">
      <div class="page-shell knowledge-shell">
        <header class="knowledge-header">
          <h2 class="section-heading">心理健康知识库</h2>
          <p class="section-subtitle">按关键词和分类快速检索，沉淀可复用的支持内容。</p>
        </header>

        <section class="glass-panel toolbar-panel">
          <el-input
            v-model="searchKeyword"
            placeholder="搜索标题或正文关键词"
            :prefix-icon="Search"
            clearable
            class="search-input"
          />
          <el-select v-model="activeCategory" clearable placeholder="全部分类" class="category-select">
            <el-option label="全部分类" value="" />
            <el-option v-for="category in categoryOptions" :key="category" :label="category" :value="category" />
          </el-select>
          <el-button :loading="loading" @click="loadArticles">刷新</el-button>
        </section>

        <section v-if="filteredArticles.length > 0" class="article-grid">
          <article
            v-for="article in filteredArticles"
            :key="article.id"
            class="data-card article-card"
            role="button"
            tabindex="0"
            @click="viewArticle(article)"
            @keydown.enter.prevent="viewArticle(article)"
          >
            <div class="article-top">
              <el-tag size="small" effect="plain">{{ article.category || '未分类' }}</el-tag>
              <span>{{ formatDate(article.created_at) }}</span>
            </div>
            <h3>{{ article.title || '未命名文章' }}</h3>
            <p>{{ article.content || '暂无摘要' }}</p>
            <div class="article-footer">
              <span class="article-author">
                <el-icon><User /></el-icon>
                {{ article.author || '系统' }}
              </span>
              <el-button type="primary" link @click.stop="viewArticle(article)">查看详情</el-button>
            </div>
          </article>
        </section>

        <section v-else-if="loading" class="glass-panel empty-panel">
          <el-skeleton :rows="6" animated />
        </section>

        <section v-else class="glass-panel empty-panel">
          <el-empty description="暂无符合条件的文章" />
        </section>
      </div>
    </div>

    <el-dialog
      v-model="detailVisible"
      width="min(860px, 92vw)"
      :title="selectedArticle?.title || '文章详情'"
      top="8vh"
    >
      <div class="detail-meta">
        <el-tag size="small">{{ selectedArticle?.category || '未分类' }}</el-tag>
        <span>{{ formatDate(selectedArticle?.created_at) }}</span>
      </div>
      <div class="detail-content">{{ selectedArticle?.content || '暂无正文内容' }}</div>
      <template #footer>
        <el-button @click="detailVisible = false">关闭</el-button>
      </template>
    </el-dialog>
  </MainLayout>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { Search, User } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import MainLayout from '@/components/layout/MainLayout.vue'
import { getKnowledgeArticles } from '@/api/knowledge'

const loading = ref(false)
const searchKeyword = ref('')
const activeCategory = ref('')
const articles = ref([])
const detailVisible = ref(false)
const selectedArticle = ref(null)

const categoryOptions = computed(() => {
  const categories = new Set()
  articles.value.forEach((item) => {
    if (item.category) categories.add(item.category)
  })
  return Array.from(categories)
})

const filteredArticles = computed(() => {
  const keyword = searchKeyword.value.trim().toLowerCase()
  return articles.value.filter((item) => {
    const byCategory = !activeCategory.value || item.category === activeCategory.value
    const byKeyword =
      !keyword ||
      String(item.title || '').toLowerCase().includes(keyword) ||
      String(item.content || '').toLowerCase().includes(keyword)
    return byCategory && byKeyword
  })
})

const formatDate = (value) => {
  if (!value) return '-'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return String(value)
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(
    date.getDate()
  ).padStart(2, '0')} ${String(date.getHours()).padStart(2, '0')}:${String(
    date.getMinutes()
  ).padStart(2, '0')}`
}

const viewArticle = (article) => {
  selectedArticle.value = article
  detailVisible.value = true
}

const loadArticles = async () => {
  loading.value = true
  try {
    const data = await getKnowledgeArticles({ page: 1, per_page: 100 })
    articles.value = data?.articles || []
  } catch (error) {
    ElMessage.error(error?.response?.data?.error || error?.message || '加载知识库失败')
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  loadArticles()
})
</script>

<style scoped lang="scss">
.knowledge-page {
  height: 100%;
  overflow-y: auto;
}

.knowledge-shell {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.knowledge-header {
  padding: 10px 4px 4px;
}

.toolbar-panel {
  padding: 14px;
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}

.search-input {
  min-width: 260px;
  flex: 1;
}

.category-select {
  width: 180px;
}

.article-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 12px;
}

.article-card {
  padding: 14px;
}

.article-top {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  align-items: center;
  color: var(--text-light);
  font-size: 12px;
}

.article-card h3 {
  margin: 12px 0 8px;
  font-size: 18px;
  line-height: 1.35;
  color: var(--text-primary);
}

.article-card p {
  margin: 0;
  color: var(--text-secondary);
  font-size: 14px;
  line-height: 1.7;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
  min-height: 72px;
}

.article-footer {
  margin-top: 12px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.article-author {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--text-light);
}

.empty-panel {
  padding: 16px;
}

.detail-meta {
  display: flex;
  gap: 8px;
  align-items: center;
  color: var(--text-light);
  margin-bottom: 12px;
  font-size: 12px;
}

.detail-content {
  max-height: 52vh;
  overflow-y: auto;
  white-space: pre-wrap;
  line-height: 1.8;
  color: var(--text-secondary);
}

@media (max-width: 768px) {
  .toolbar-panel {
    padding: 12px;
  }

  .category-select {
    width: 100%;
  }
}
</style>
