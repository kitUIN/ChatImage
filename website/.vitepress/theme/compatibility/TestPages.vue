<script setup>
import { useDocs } from '../useDocs.mjs'
import { sourceReport } from '../../../data/2.0.1/mc121.mjs'
import TestExplorer from './TestExplorer.vue'
import FeatureMatrix from './FeatureMatrix.vue'
import './tests.css'

const { meta, url, t } = useDocs()
const [, category, detail] = meta.value.id.split('.')
const loaders = { fabric: 'Fabric', forge: 'Forge', neoforge: 'NeoForge' }
const versions = { v200: '2.0.0', v201: '2.0.1', mc121: sourceReport }
</script>
<template>
  <TestExplorer v-if="!category"/>
  <TestExplorer v-else-if="category === 'reports' && detail" :report="versions[detail]" :compare="detail === 'compare'"/>
  <FeatureMatrix v-else-if="category === 'clients'" :loader="loaders[detail]"/>
  <FeatureMatrix v-else-if="category === 'servers' && detail === 'native'" server/>
  <section v-else-if="category === 'servers' && ['paper', 'leaves'].includes(detail)" class="test-ui server-banner">
    <div class="top">
      <a :href="url('compatibility.reports.v201') + '?play=' + (detail === 'paper' ? 'Paper' : 'Leaves')">
        {{ t('查看 2.0.1 测试结果', 'View 2.0.1 test results') }} →
      </a>
      <a :href="url('compatibility.reports.compare') + '?play=' + (detail === 'paper' ? 'Paper' : 'Leaves')">{{ t('对比 2.0.0 与 2.0.1', 'Compare 2.0.0 and 2.0.1') }} →</a>
    </div>
  </section>
</template>
