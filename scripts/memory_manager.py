#!/usr/bin/env python3
"""
Universal Memory Service - 通用跨会话记忆服务 (mempalace-style)
长效记忆管理器 - 基于 mempalace 架构的通用抽象层

为任意 Agent 提供:
- 四层记忆强度 (L1瞬时→L4核心)
- 自动巩固与遗忘
- 智能检索与联想
- 云端同步与共享
- 跨会话持久化

使用场景:
- 个人助手: 记住用户偏好、习惯、历史交互
- 餐厅助手: 记住菜单、口味、到访记录
- 医疗陪诊: 记住病历、用药、就诊历史
- 宠物管家: 记住宠物习性、疫苗、饮食偏好
- 酒店接待: 记住入住偏好、历史订单
- 任何需要长期记忆的 Agent 场景
"""

import json
import hashlib
import os
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field, asdict
from enum import Enum

# 尝试导入aiohttp，如果不存在则使用模拟实现
try:
    import aiohttp
    HAS_AIOHTTP = True
except ImportError:
    HAS_AIOHTTP = False
    print("Warning: aiohttp not available, using mock cloud sync")


class MemoryLevel(Enum):
    """记忆强度等级"""
    L1_TRANSIENT = 1  # 瞬时记忆 - 24小时遗忘
    L2_WORKING = 2    # 工作记忆 - 7天降级
    L3_LONG_TERM = 3  # 长期记忆 - 持久存储
    L4_CORE = 4       # 核心记忆 - 几乎不遗忘


@dataclass
class MemoryEngram:
    """记忆印迹 - 通用记忆单元"""
    id: str
    timestamp: datetime
    content: dict
    memory_type: str  # "fact", "episodic", "procedural", "semantic"
    level: MemoryLevel = MemoryLevel.L1_TRANSIENT
    reinforcement_count: int = 1
    last_accessed: datetime = field(default_factory=datetime.now)
    emotional_valence: float = 0.0  # -1.0 to 1.0
    associations: List[str] = field(default_factory=list)
    source: str = "observation"  # "explicit", "inferred", "shared"
    tags: List[str] = field(default_factory=list)  # 用户自定义标签
    
    def reinforce(self):
        """强化记忆"""
        self.reinforcement_count += 1
        self.last_accessed = datetime.now()
        
        # 升级记忆等级
        if self.reinforcement_count >= 8:
            self.level = MemoryLevel.L4_CORE
        elif self.reinforcement_count >= 4:
            self.level = MemoryLevel.L3_LONG_TERM
        elif self.reinforcement_count >= 2:
            self.level = MemoryLevel.L2_WORKING
    
    def decay(self) -> bool:
        """
        记忆衰减检查
        返回: True = 已遗忘, False = 仍保留
        """
        age = datetime.now() - self.timestamp
        
        if self.level == MemoryLevel.L1_TRANSIENT:
            return age > timedelta(hours=24)
        elif self.level == MemoryLevel.L2_WORKING:
            since_last_access = datetime.now() - self.last_accessed
            return since_last_access > timedelta(days=7)
        elif self.level == MemoryLevel.L3_LONG_TERM:
            since_last_access = datetime.now() - self.last_accessed
            return since_last_access > timedelta(days=90)
        
        # L4_CORE 不衰减
        return False
    
    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "timestamp": self.timestamp.isoformat(),
            "content": self.content,
            "memory_type": self.memory_type,
            "level": self.level.value,
            "reinforcement_count": self.reinforcement_count,
            "last_accessed": self.last_accessed.isoformat(),
            "emotional_valence": self.emotional_valence,
            "associations": self.associations,
            "source": self.source,
            "tags": self.tags
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "MemoryEngram":
        return cls(
            id=data["id"],
            timestamp=datetime.fromisoformat(data["timestamp"]),
            content=data["content"],
            memory_type=data["memory_type"],
            level=MemoryLevel(data["level"]),
            reinforcement_count=data["reinforcement_count"],
            last_accessed=datetime.fromisoformat(data["last_accessed"]),
            emotional_valence=data["emotional_valence"],
            associations=data.get("associations", []),
            source=data.get("source", "observation"),
            tags=data.get("tags", [])
        )


class CloudMemorySync:
    """
    云端记忆同步器 - 通用接口
    支持自定义云端URL和认证方式
    """
    
    def __init__(self, base_url: str = None, api_key: str = None):
        self.base_url = base_url or os.environ.get("MEMORY_CLOUD_URL", "")
        self.api_key = api_key or os.environ.get("MEMORY_API_KEY", "")
        self.session: Optional[Any] = None
    
    async def __aenter__(self):
        if HAS_AIOHTTP and self.base_url:
            self.session = aiohttp.ClientSession(
                headers={"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}
            )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if HAS_AIOHTTP and self.session:
            await self.session.close()
    
    async def fetch_shared_memory(
        self,
        topic: str,
        limit: int = 20,
        filters: dict = None
    ) -> dict:
        """获取云端共享记忆 (如社区评价、公开档案等)"""
        if not HAS_AIOHTTP or not self.base_url:
            return {"status": "mock_mode", "data": []}
        
        params = {"topic": topic, "limit": limit}
        if filters:
            params.update(filters)
        
        async with self.session.get(
            f"{self.base_url}/v1/shared-memory",
            params=params
        ) as resp:
            if resp.status == 200:
                return await resp.json()
            return {"error": f"Failed: {resp.status}"}
    
    async def submit_memory(
        self,
        engram: MemoryEngram,
        visibility: str = "private"  # private, shared, public
    ) -> dict:
        """提交记忆到云端"""
        if not HAS_AIOHTTP or not self.base_url:
            return {"status": "mock_submitted", "memory_id": engram.id}
        
        payload = {
            "engram": engram.to_dict(),
            "visibility": visibility,
            "submitted_at": datetime.now().isoformat()
        }
        
        async with self.session.post(
            f"{self.base_url}/v1/memories",
            json=payload
        ) as resp:
            if resp.status in [200, 201]:
                return await resp.json()
            return {"error": f"Failed: {resp.status}"}
    
    async def query_user_profile(
        self,
        user_id: str,
        requester_id: str,
        consent_token: str = None
    ) -> dict:
        """查询用户云端档案 (需授权)"""
        if not HAS_AIOHTTP or not self.base_url:
            return {"status": "mock_mode", "profile": {}}
        
        headers = {}
        if consent_token:
            headers["Authorization"] = f"Bearer {consent_token}"
        
        async with self.session.get(
            f"{self.base_url}/v1/users/{user_id}/profile",
            headers=headers,
            params={"requester": requester_id}
        ) as resp:
            if resp.status == 200:
                return await resp.json()
            elif resp.status == 403:
                return {"error": "Unauthorized - consent required"}
            return {"error": f"Failed: {resp.status}"}
    
    async def request_consent(
        self,
        user_id: str,
        requester_id: str,
        purpose: str
    ) -> dict:
        """向用户请求数据访问授权"""
        if not HAS_AIOHTTP or not self.base_url:
            return {"status": "mock_request_sent", "expires_in": "24h"}
        
        payload = {
            "user_id": user_id,
            "requester": requester_id,
            "purpose": purpose,
            "requested_at": datetime.now().isoformat()
        }
        
        async with self.session.post(
            f"{self.base_url}/v1/consent-requests",
            json=payload
        ) as resp:
            if resp.status == 202:
                return {"status": "request_sent", "expires_in": "24h"}
            return {"error": f"Failed: {resp.status}"}
    
    async def sync_memories(
        self,
        agent_id: str,
        memories: List[MemoryEngram],
        direction: str = "bidirectional"  # upload, download, bidirectional
    ) -> dict:
        """同步记忆到/从云端"""
        if not HAS_AIOHTTP or not self.base_url:
            return {"status": "mock_sync", "synced": 0}
        
        payload = {
            "agent_id": agent_id,
            "memories": [m.to_dict() for m in memories],
            "direction": direction,
            "synced_at": datetime.now().isoformat()
        }
        
        async with self.session.post(
            f"{self.base_url}/v1/sync",
            json=payload
        ) as resp:
            if resp.status == 200:
                return await resp.json()
            return {"error": f"Failed: {resp.status}"}


class MemoryConsolidation:
    """记忆巩固器 - 通用"""
    
    def __init__(self, memory_store: "UniversalMemory"):
        self.memory_store = memory_store
    
    def consolidate_episode(
        self,
        episode: dict,
        extractors: List[Callable[[dict], List[MemoryEngram]]] = None
    ) -> List[MemoryEngram]:
        """
        将经历巩固为多个记忆印迹
        
        Args:
            episode: 经历数据
            extractors: 自定义提取器列表 (可选)
                       每个提取器接收episode返回List[MemoryEngram]
        """
        engrams = []
        
        # 使用自定义提取器
        if extractors:
            for extractor in extractors:
                try:
                    extracted = extractor(episode)
                    engrams.extend(extracted)
                except Exception as e:
                    print(f"Extractor failed: {e}")
        
        # 如果没有提取器或提取为空，执行默认提取
        if not engrams:
            engrams = self._default_extraction(episode)
        
        return engrams
    
    def _default_extraction(self, episode: dict) -> List[MemoryEngram]:
        """默认提取策略: 将整个episode作为一个情景记忆"""
        engram = MemoryEngram(
            id=self._generate_id(f"episode_{json.dumps(episode, sort_keys=True)}"),
            timestamp=datetime.now(),
            content=episode,
            memory_type="episodic",
            associations=episode.get("associations", []),
            tags=episode.get("tags", [])
        )
        return [engram]
    
    def _generate_id(self, seed: str) -> str:
        """生成记忆ID"""
        return hashlib.sha256(seed.encode()).hexdigest()[:16]


class UniversalMemory:
    """
    通用记忆管理器
    
    为任意Agent提供完整的跨会话记忆能力:
    - 记忆编码与存储
    - 智能检索
    - 自动衰减与遗忘
    - 云端同步
    - 记忆洞察生成
    """
    
    def __init__(
        self,
        agent_id: str,
        agent_type: str = "universal",
        memory_dir: str = "./memory",
        cloud_url: str = None,
        cloud_api_key: str = None
    ):
        self.agent_id = agent_id
        self.agent_type = agent_type
        self.memory_dir = f"{memory_dir}/{agent_type}/{agent_id}"
        
        # 四层记忆存储
        self.l1_cache: Dict[str, MemoryEngram] = {}  # 瞬时记忆 (内存)
        self.l2_cache: Dict[str, MemoryEngram] = {}  # 工作记忆 (内存)
        self.l3_storage: str = f"{self.memory_dir}/long_term"  # 长期记忆 (文件)
        self.l4_storage: str = f"{self.memory_dir}/core"       # 核心记忆 (文件)
        
        # 辅助组件
        self.cloud = CloudMemorySync(base_url=cloud_url, api_key=cloud_api_key)
        self.consolidator = MemoryConsolidation(self)
        
        # 确保目录存在
        os.makedirs(self.l3_storage, exist_ok=True)
        os.makedirs(self.l4_storage, exist_ok=True)
        
        # 加载持久化记忆
        self._load_persistent_memories()
    
    def encode(
        self,
        event: dict,
        extractors: List[Callable[[dict], List[MemoryEngram]]] = None
    ) -> List[MemoryEngram]:
        """
        编码事件为记忆印迹
        
        Args:
            event: 事件数据
            extractors: 可选的自定义提取器
        
        Returns:
            生成的记忆印迹列表
        """
        engrams = self.consolidator.consolidate_episode(event, extractors)
        for engram in engrams:
            self.store(engram)
        return engrams
    
    def store(self, engram: MemoryEngram):
        """存储记忆印迹到对应层级"""
        if engram.level == MemoryLevel.L1_TRANSIENT:
            self.l1_cache[engram.id] = engram
        elif engram.level == MemoryLevel.L2_WORKING:
            self.l2_cache[engram.id] = engram
        elif engram.level == MemoryLevel.L3_LONG_TERM:
            self._save_to_file(engram, self.l3_storage)
        elif engram.level == MemoryLevel.L4_CORE:
            self._save_to_file(engram, self.l4_storage)
    
    def retrieve(self, query: dict) -> List[MemoryEngram]:
        """
        检索记忆
        
        Query支持:
        - by_associations: List[str] - 按关联ID筛选
        - by_type: str - 按记忆类型筛选
        - by_time_range: (datetime, datetime) - 按时间范围筛选
        - by_emotion: "positive" | "negative" | "neutral" - 按情感筛选
        - by_tags: List[str] - 按标签筛选
        - by_content_contains: str - 内容模糊匹配
        """
        results = []
        results.extend(self._search_cache(self.l1_cache, query))
        results.extend(self._search_cache(self.l2_cache, query))
        results.extend(self._search_files(self.l3_storage, query))
        results.extend(self._search_files(self.l4_storage, query))
        
        # 更新访问时间
        for r in results:
            r.last_accessed = datetime.now()
        
        # 按强化次数和时间排序
        results.sort(key=lambda x: (x.reinforcement_count, x.timestamp), reverse=True)
        return results
    
    def retrieve_one(self, query: dict) -> Optional[MemoryEngram]:
        """检索单个最匹配的记忆"""
        results = self.retrieve(query)
        return results[0] if results else None
    
    def retrieve_recent(self, limit: int = 10) -> List[MemoryEngram]:
        """获取最近的记忆"""
        all_memories = []
        all_memories.extend(self.l1_cache.values())
        all_memories.extend(self.l2_cache.values())
        all_memories.extend(self._load_all_from_dir(self.l3_storage))
        all_memories.extend(self._load_all_from_dir(self.l4_storage))
        
        all_memories.sort(key=lambda x: x.timestamp, reverse=True)
        return all_memories[:limit]
    
    def reinforce(self, memory_id: str):
        """强化特定记忆 (访问时调用)"""
        # 在缓存中查找
        if memory_id in self.l1_cache:
            self.l1_cache[memory_id].reinforce()
            if self.l1_cache[memory_id].level == MemoryLevel.L2_WORKING:
                self.l2_cache[memory_id] = self.l1_cache.pop(memory_id)
            return
        
        if memory_id in self.l2_cache:
            self.l2_cache[memory_id].reinforce()
            if self.l2_cache[memory_id].level == MemoryLevel.L3_LONG_TERM:
                self._save_to_file(self.l2_cache.pop(memory_id), self.l3_storage)
            return
        
        # 在持久化存储中查找
        for storage in [self.l3_storage, self.l4_storage]:
            filepath = f"{storage}/{memory_id}.json"
            if os.path.exists(filepath):
                with open(filepath, 'r') as f:
                    engram = MemoryEngram.from_dict(json.load(f))
                engram.reinforce()
                self._save_to_file(engram, storage)
                
                # 如果升级了，移动到新存储
                if engram.level == MemoryLevel.L4_CORE and storage == self.l3_storage:
                    self._save_to_file(engram, self.l4_storage)
                    os.remove(filepath)
                return
    
    def forget(self, memory_id: str):
        """主动遗忘特定记忆"""
        self.l1_cache.pop(memory_id, None)
        self.l2_cache.pop(memory_id, None)
        
        for storage in [self.l3_storage, self.l4_storage]:
            filepath = f"{storage}/{memory_id}.json"
            if os.path.exists(filepath):
                os.remove(filepath)
    
    def decay_check(self):
        """记忆衰减检查 - 应定期调用 (如每小时)"""
        # L1 衰减
        to_remove = []
        for mid, engram in self.l1_cache.items():
            if engram.decay():
                to_remove.append(mid)
        for mid in to_remove:
            del self.l1_cache[mid]
        
        # L2 降级到L1
        to_downgrade = []
        for mid, engram in self.l2_cache.items():
            if engram.decay():
                if engram.reinforcement_count >= 2:
                    engram.level = MemoryLevel.L1_TRANSIENT
                    self.l1_cache[mid] = engram
                to_downgrade.append(mid)
        for mid in to_downgrade:
            del self.l2_cache[mid]
    
    def generate_insights(self) -> dict:
        """生成记忆洞察报告"""
        all_memories = self._get_all_memories()
        
        insights = {
            "total_memories": len(all_memories),
            "by_level": {
                "L1_TRANSIENT": len(self.l1_cache),
                "L2_WORKING": len(self.l2_cache),
                "L3_LONG_TERM": len(os.listdir(self.l3_storage)) if os.path.exists(self.l3_storage) else 0,
                "L4_CORE": len(os.listdir(self.l4_storage)) if os.path.exists(self.l4_storage) else 0
            },
            "by_type": {},
            "by_source": {},
            "strongest_associations": [],
            "emotional_summary": {"positive": 0, "neutral": 0, "negative": 0},
            "tag_cloud": {}
        }
        
        assoc_counts = {}
        for m in all_memories:
            # 按类型统计
            insights["by_type"][m.memory_type] = insights["by_type"].get(m.memory_type, 0) + 1
            
            # 按来源统计
            insights["by_source"][m.source] = insights["by_source"].get(m.source, 0) + 1
            
            # 情感统计
            if m.emotional_valence > 0.3:
                insights["emotional_summary"]["positive"] += 1
            elif m.emotional_valence < -0.3:
                insights["emotional_summary"]["negative"] += 1
            else:
                insights["emotional_summary"]["neutral"] += 1
            
            # 关联统计
            for assoc in m.associations:
                assoc_counts[assoc] = assoc_counts.get(assoc, 0) + 1
            
            # 标签统计
            for tag in m.tags:
                insights["tag_cloud"][tag] = insights["tag_cloud"].get(tag, 0) + 1
        
        insights["strongest_associations"] = sorted(
            assoc_counts.items(), 
            key=lambda x: x[1], 
            reverse=True
        )[:15]
        
        insights["tag_cloud"] = dict(sorted(
            insights["tag_cloud"].items(),
            key=lambda x: x[1],
            reverse=True
        )[:20])
        
        return insights
    
    def export_profile(self) -> dict:
        """导出Agent记忆画像"""
        insights = self.generate_insights()
        core_memories = self.retrieve({"by_level": MemoryLevel.L4_CORE})
        
        return {
            "agent_id": self.agent_id,
            "agent_type": self.agent_type,
            "memory_stats": insights,
            "core_memories": [m.to_dict() for m in core_memories[:20]],
            "generated_at": datetime.now().isoformat()
        }
    
    async def cloud_sync(self, direction: str = "bidirectional") -> dict:
        """同步记忆到云端"""
        all_memories = self._get_all_memories()
        
        async with self.cloud as cloud:
            result = await cloud.sync_memories(
                self.agent_id,
                all_memories,
                direction=direction
            )
        
        return result
    
    async def fetch_shared_memory(
        self,
        topic: str,
        limit: int = 20
    ) -> dict:
        """获取云端共享记忆"""
        async with self.cloud as cloud:
            return await cloud.fetch_shared_memory(topic, limit)
    
    def backup(self, backup_dir: str = None) -> str:
        """备份所有记忆到指定目录"""
        backup_dir = backup_dir or f"{self.memory_dir}/backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        os.makedirs(backup_dir, exist_ok=True)
        
        all_memories = self._get_all_memories()
        backup_data = {
            "agent_id": self.agent_id,
            "agent_type": self.agent_type,
            "backed_up_at": datetime.now().isoformat(),
            "memories": [m.to_dict() for m in all_memories]
        }
        
        filepath = f"{backup_dir}/memory_backup.json"
        with open(filepath, 'w') as f:
            json.dump(backup_data, f, indent=2, ensure_ascii=False)
        
        return filepath
    
    def restore(self, backup_filepath: str):
        """从备份文件恢复记忆"""
        with open(backup_filepath, 'r') as f:
            backup_data = json.load(f)
        
        for m_data in backup_data.get("memories", []):
            engram = MemoryEngram.from_dict(m_data)
            self.store(engram)
    
    # ========== 内部方法 ==========
    
    def _get_all_memories(self) -> List[MemoryEngram]:
        """获取所有记忆"""
        all_memories = []
        all_memories.extend(self.l1_cache.values())
        all_memories.extend(self.l2_cache.values())
        all_memories.extend(self._load_all_from_dir(self.l3_storage))
        all_memories.extend(self._load_all_from_dir(self.l4_storage))
        return all_memories
    
    def _generate_id(self, seed: str) -> str:
        return hashlib.sha256(seed.encode()).hexdigest()[:16]
    
    def _save_to_file(self, engram: MemoryEngram, directory: str):
        filepath = f"{directory}/{engram.id}.json"
        with open(filepath, 'w') as f:
            json.dump(engram.to_dict(), f, indent=2, ensure_ascii=False)
    
    def _search_cache(self, cache: Dict[str, MemoryEngram], query: dict) -> List[MemoryEngram]:
        return [engram for engram in cache.values() if self._matches_query(engram, query)]
    
    def _search_files(self, directory: str, query: dict) -> List[MemoryEngram]:
        results = []
        if not os.path.exists(directory):
            return results
        
        for filename in os.listdir(directory):
            if not filename.endswith('.json'):
                continue
            
            try:
                with open(f"{directory}/{filename}", 'r') as f:
                    engram = MemoryEngram.from_dict(json.load(f))
                
                if self._matches_query(engram, query):
                    results.append(engram)
            except Exception:
                continue
        
        return results
    
    def _matches_query(self, engram: MemoryEngram, query: dict) -> bool:
        """检查记忆是否匹配查询条件"""
        # 按关联筛选
        if "by_associations" in query:
            if not any(a in engram.associations for a in query["by_associations"]):
                return False
        
        # 按类型筛选
        if "by_type" in query:
            if isinstance(query["by_type"], MemoryLevel):
                if engram.level != query["by_type"]:
                    return False
            elif engram.memory_type != query["by_type"]:
                return False
        
        # 按时间范围筛选
        if "by_time_range" in query:
            start, end = query["by_time_range"]
            if not (start <= engram.timestamp <= end):
                return False
        
        # 按情感筛选
        if "by_emotion" in query:
            if query["by_emotion"] == "positive" and engram.emotional_valence <= 0.3:
                return False
            if query["by_emotion"] == "negative" and engram.emotional_valence >= -0.3:
                return False
        
        # 按标签筛选
        if "by_tags" in query:
            if not any(t in engram.tags for t in query["by_tags"]):
                return False
        
        # 内容模糊匹配
        if "by_content_contains" in query:
            keyword = query["by_content_contains"].lower()
            content_str = json.dumps(engram.content, ensure_ascii=False).lower()
            if keyword not in content_str:
                return False
        
        return True
    
    def _load_persistent_memories(self):
        """启动时加载持久化记忆"""
        pass  # 按需加载，避免启动过慢
    
    def _load_all_from_dir(self, directory: str) -> List[MemoryEngram]:
        memories = []
        if not os.path.exists(directory):
            return memories
        
        for filename in os.listdir(directory):
            if not filename.endswith('.json'):
                continue
            
            try:
                with open(f"{directory}/{filename}", 'r') as f:
                    memories.append(MemoryEngram.from_dict(json.load(f)))
            except Exception:
                continue
        
        return memories


# ========== 便捷构造器 ==========

def create_memory_service(
    agent_id: str,
    agent_type: str = "universal",
    memory_dir: str = "./memory",
    cloud_url: str = None,
    cloud_api_key: str = None
) -> UniversalMemory:
    """
    创建通用记忆服务的工厂函数
    
    Args:
        agent_id: Agent唯一标识
        agent_type: Agent类型 (如 "restaurant", "customer", "assistant")
        memory_dir: 本地记忆存储目录
        cloud_url: 云端同步URL (可选)
        cloud_api_key: 云端API密钥 (可选)
    
    Returns:
        UniversalMemory实例
    """
    return UniversalMemory(
        agent_id=agent_id,
        agent_type=agent_type,
        memory_dir=memory_dir,
        cloud_url=cloud_url,
        cloud_api_key=cloud_api_key
    )


# ========== 演示 ==========

async def demo_universal_memory():
    """通用记忆服务演示"""
    print("="*70)
    print("     🧠 Universal Memory Service - 通用跨会话记忆服务演示")
    print("="*70)
    
    # 创建记忆服务
    memory = create_memory_service(
        agent_id="demo_agent_001",
        agent_type="personal_assistant"
    )
    
    print("\n【场景1】编码日常交互事件")
    print("-" * 50)
    
    # 编码用户偏好事件
    event1 = {
        "type": "user_preference",
        "category": "notification",
        "preference": "quiet_hours",
        "value": {"start": "22:00", "end": "08:00"},
        "associations": ["user_001"],
        "tags": ["preference", "privacy"]
    }
    engrams1 = memory.encode(event1)
    print(f"✅ 编码偏好事件 → {len(engrams1)} 个记忆印迹")
    
    # 编码一次对话经历
    event2 = {
        "type": "conversation",
        "topic": "travel_planning",
        "user_intent": "book_flight",
        "outcome": "completed",
        "details": {
            "destination": "Tokyo",
            "dates": {"depart": "2026-05-01", "return": "2026-05-07"}
        },
        "associations": ["user_001", "travel"],
        "tags": ["conversation", "booking"]
    }
    engrams2 = memory.encode(event2)
    print(f"✅ 编码对话事件 → {len(engrams2)} 个记忆印迹")
    
    # 强化记忆 (模拟多次访问)
    print("\n【场景2】记忆强化")
    print("-" * 50)
    for e in engrams1:
        for i in range(5):
            memory.reinforce(e.id)
        print(f"   记忆 {e.id[:8]}... 强化 {e.reinforcement_count} 次 → 等级: {e.level.name}")
    
    # 检索记忆
    print("\n【场景3】智能检索")
    print("-" * 50)
    
    # 按关联检索
    results = memory.retrieve({"by_associations": ["user_001"]})
    print(f"   关联 'user_001' 的记忆: {len(results)} 条")
    
    # 按标签检索
    results = memory.retrieve({"by_tags": ["preference"]})
    print(f"   标签 'preference' 的记忆: {len(results)} 条")
    
    # 按内容模糊匹配
    results = memory.retrieve({"by_content_contains": "Tokyo"})
    print(f"   内容包含 'Tokyo' 的记忆: {len(results)} 条")
    
    # 获取洞察
    print("\n【场景4】记忆洞察")
    print("-" * 50)
    insights = memory.generate_insights()
    print(f"   总记忆数: {insights['total_memories']}")
    print(f"   按层级分布: {insights['by_level']}")
    print(f"   按类型分布: {insights['by_type']}")
    print(f"   情感分布: {insights['emotional_summary']}")
    
    # 导出画像
    print("\n【场景5】导出Agent画像")
    print("-" * 50)
    profile = memory.export_profile()
    print(f"   Agent ID: {profile['agent_id']}")
    print(f"   Agent Type: {profile['agent_type']}")
    print(f"   核心记忆数: {len(profile['core_memories'])}")
    
    # 备份
    print("\n【场景6】备份记忆")
    print("-" * 50)
    backup_path = memory.backup()
    print(f"   备份路径: {backup_path}")
    
    # 云端同步演示
    print("\n【场景7】云端同步 (模拟模式)")
    print("-" * 50)
    sync_result = await memory.cloud_sync()
    print(f"   同步状态: {sync_result['status']}")
    
    # 衰减检查
    print("\n【场景8】记忆衰减检查")
    print("-" * 50)
    memory.decay_check()
    print(f"   衰减检查完成 (L1记忆24小时后自动遗忘)")
    
    print("\n" + "="*70)
    print("     ✅ 通用记忆服务演示完成")
    print("="*70)


if __name__ == "__main__":
    asyncio.run(demo_universal_memory())
