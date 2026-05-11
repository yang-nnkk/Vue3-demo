/** 路由配置：定义页面路径、导航菜单项。 */
import { createRouter, createWebHistory } from 'vue-router';
import HomeView from '../views/HomeView.vue';

const routes = [
    {
        path: '/',
        name: 'Welcome',
        component: () => import('@/views/WellcomeView.vue'),
    },
    {
        path: '/predict/:taskId',
        redirect: to => `/home/predict/${to.params.taskId}`,
    },
    {
        path: '/home',
        name: 'Home',
        component: HomeView,
        // 定义子路由，包含首页、上传数据、预测结果、历史记录、合并预测等页面
        children: [
            // 首页（默认子路由）
            {
                path: '',
                name: 'Dashboard',
                component: () => import('@/views/DashboardView.vue'),
                meta: { title: '首页', icon: 'home' },
            },
            // 上传数据页面
            {
                path: 'upload',
                name: 'Upload',
                component: () => import('@/views/UploadView.vue'),
                meta: { title: '上传数据', icon: 'upload' },
            },
            // 预测结果页面（隐藏导航菜单项）
            {
                path: 'predict/:taskId',
                name: 'Predict',
                component: () => import('@/views/PredictView.vue'),
                meta: { title: '预测结果', icon: 'chart', hidden: true },
            },
            // 历史记录页面
            {
                path: 'history',
                name: 'History',
                component: () => import('@/views/HistoryView.vue'),
                meta: { title: '历史记录', icon: 'history' },
            },
            // 合并预测页面
            {
                path: 'merge',
                name: 'Merge',
                component: () => import('@/views/MergeView.vue'),
                meta: { title: '合并预测', icon: 'merge' },
            },
        ],
    },
];

const router = createRouter({
    history: createWebHistory(),
    routes,
});

// 导出导航菜单项（过滤掉 hidden 路由）
export const navItems = routes.find(r => r.name === 'Home')?.children?.map(child => ({ ...child, path: '/home' + (child.path ? '/' + child.path : '') }))?.filter(r => !r.meta?.hidden) || [];

export default router;
