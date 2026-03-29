#!/usr/bin/env python3
"""region_alloc - Region-based memory allocator with nested scopes."""
import sys, json

class Region:
    def __init__(self, name, parent=None, size=256):
        self.name = name; self.parent = parent
        self.buffer = bytearray(size); self.offset = 0
        self.children = []; self.alive = True; self.alloc_count = 0
    
    def alloc(self, size, tag=""):
        if not self.alive: raise RuntimeError(f"Region '{self.name}' is freed")
        if self.offset + size > len(self.buffer):
            raise MemoryError(f"Region '{self.name}' exhausted ({self.offset}/{len(self.buffer)})")
        addr = self.offset; self.offset += size; self.alloc_count += 1
        return {"region": self.name, "addr": addr, "size": size, "tag": tag}
    
    def sub_region(self, name, size=128):
        child = Region(name, parent=self, size=size)
        self.children.append(child)
        return child
    
    def free(self):
        for child in self.children: child.free()
        self.alive = False; self.offset = 0; self.children.clear()
        return self.alloc_count

class RegionAllocator:
    def __init__(self):
        self.regions = {}; self.stats = {"total_allocs": 0, "total_frees": 0}
    
    def create_region(self, name, size=256):
        r = Region(name, size=size); self.regions[name] = r; return r
    
    def alloc_in(self, region_name, size, tag=""):
        r = self.regions[region_name]
        a = r.alloc(size, tag); self.stats["total_allocs"] += 1; return a
    
    def free_region(self, name):
        r = self.regions.get(name)
        if r:
            count = r.free(); self.stats["total_frees"] += count
            del self.regions[name]
            return count
        return 0
    
    def report(self):
        regions = {}
        for name, r in self.regions.items():
            regions[name] = {"used": r.offset, "capacity": len(r.buffer),
                           "allocs": r.alloc_count, "children": len(r.children)}
        return {**self.stats, "active_regions": len(self.regions), "regions": regions}

def main():
    ra = RegionAllocator()
    print("Region allocator demo\n")
    r1 = ra.create_region("request", 512)
    ra.alloc_in("request", 64, "headers")
    ra.alloc_in("request", 128, "body")
    sub = r1.sub_region("temp", 64)
    sub.alloc(32, "scratch")
    print(f"Before free: {json.dumps(ra.report(), indent=2)}")
    freed = ra.free_region("request")
    print(f"\nFreed {freed} allocations")
    print(f"After free: {json.dumps(ra.report(), indent=2)}")
    # Multiple regions
    for i in range(5):
        ra.create_region(f"req_{i}", 128)
        ra.alloc_in(f"req_{i}", 32, f"data_{i}")
    print(f"\n5 active: {json.dumps(ra.report(), indent=2)}")

if __name__ == "__main__":
    main()
