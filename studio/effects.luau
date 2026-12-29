-- STEP B. Run with execute_luau in Edit after 1_tool.luau. One line a weapon is all it needs; running it again replaces every effect of these weapons, nothing else.
-- theme: petals, embers, frost, lightning, void, holy or steel. main: the weapon's own colour, hot: its lightest, deep: its darkest.
local WEAPONS = {
@LINES@
}
local TEX = { glow = 0, glint = 0, spark = 0, ring = 0, trail = 0, slash = 0, petal = 0, ember = 0, shard = 0, wisp = 0, smoke = 0, bolt = 0 } -- asset ids after the upload; only those the themes use

local R, V2, V3 = NumberRange.new, Vector2.new, Vector3.new
-- bit: what drifts and flies. rest: how it leaves the blade. arc: life, core light. fall: weight of the bits after a hit
local THEMES = {
	petals = { bit = "petal", size = 0.16, rate = 5, speed = R(0.2, 0.7), life = R(1.4, 2.4), pull = V3(0.5, -1.1, 0.2), spin = 120, glint = 1.1, light = 0.25, fall = -7, burst = 14, ring = true },
	embers = { bit = "ember", size = 0.11, rate = 9, speed = R(0.6, 1.6), life = R(0.7, 1.3), pull = V3(0, 2.2, 0), spin = 60, glint = 0, light = 0.9, fall = -26, burst = 18, smoke = true },
	frost = { bit = "shard", size = 0.12, rate = 3, speed = R(0.1, 0.4), life = R(1, 1.8), pull = V3(0, -1.6, 0), spin = 40, glint = 1.6, light = 0.6, fall = -30, burst = 14, smoke = true },
	lightning = { bit = "bolt", size = 0.7, rate = 2.2, speed = R(0), life = R(0.07, 0.13), pull = V3(0, 0, 0), spin = 0, glint = 0.6, light = 1, fall = 0, burst = 6, still = true },
	void = { bit = "wisp", size = 0.55, rate = 6, speed = R(0.1, 0.5), life = R(0.8, 1.4), pull = V3(0, 0.8, 0), spin = 90, glint = 0, light = 0.1, fall = 2, burst = 9, ring = true, dark = true },
	holy = { bit = "glow", size = 0.14, rate = 6, speed = R(0.2, 0.6), life = R(1.4, 2.2), pull = V3(0, 0.9, 0), spin = 0, glint = 1.4, light = 1, fall = 3, burst = 16, ring = true },
	steel = { bit = "spark", size = 0.3, rate = 0, speed = R(0), life = R(0.2, 0.3), pull = V3(0, 0, 0), spin = 0, glint = 0.8, light = 1, fall = -40, burst = 0 },
}
local function N(...) -- N(time, value, time, value ...)
	local a, k = { ... }, {}; if #a == 1 then return NumberSequence.new(a[1]) end
	for i = 1, #a, 2 do k[#k + 1] = NumberSequenceKeypoint.new(a[i], a[i + 1]) end
	return NumberSequence.new(k)
end
local function K(a, b) return ColorSequence.new(a, b or a) end
local function pic(n) assert((TEX[n] or 0) ~= 0, "upload fx_" .. n .. ".png first and fill in its id in TEX"); return "rbxassetid://" .. TEX[n] end
local UP, FLAT, FAST = Enum.NormalId.Top, Enum.ParticleOrientation.VelocityPerpendicular, Enum.ParticleOrientation.VelocityParallel

local function dress(name, w)
	local tool = assert(game.StarterPack:FindFirstChild(name), "no Tool with this name"); local t = assert(THEMES[w.theme], "no theme " .. tostring(w.theme))
	local MAIN, HOT, DEEP = Color3.fromHex(w.main), Color3.fromHex(w.hot), Color3.fromHex(w.deep); local root = tool.Handle; local blade = tool:FindFirstChild("Blade") or tool:FindFirstChild("Hilt")
	for _, d in tool:GetDescendants() do if d:GetAttribute("FX") then d:Destroy() end end
	local k = root:FindFirstChild("BladeTip") and math.clamp(root.BladeTip.Position.Y / 5.3, 0.6, 1.6) or 1 -- a dagger gets a small slash, a greatsword a large one
	local function make(class, parent, label, props, play, count, delay)
		local i = Instance.new(class); i.Name = label
		for q, x in props do i[q] = x end
		i:SetAttribute("FX", true); if play then i:SetAttribute("Play", play); i.Enabled = false end
		if class == "ParticleEmitter" and play then i.Rate = 0 end
		i:SetAttribute("Count", count); i:SetAttribute("Delay", delay); i.Parent = parent; return i
	end
	local function spot(label) local a = Instance.new("Attachment"); a.Name, a.Parent = label, root; a:SetAttribute("FX", true); return a end
	local bits = { Texture = pic(t.bit), Color = K(t.dark and MAIN or HOT, t.dark and DEEP or MAIN), Rotation = t.still and R(-40, 40) or R(0, 360), RotSpeed = R(-t.spin, t.spin), LightEmission = t.light, LightInfluence = t.light > 0.5 and 0 or 0.3 }
	local function with(more) local p = table.clone(bits); for q, x in more do p[q] = x end; return p end
	local s = t.size
	-- 1. at rest: quiet, the weapon stays the star
	if t.rate > 0 then make("ParticleEmitter", blade, "IdleBits", with { Size = N(0, t.still and s or 0, 0.15, s, 0.8, s * 0.8, 1, 0), Transparency = N(0, 0.1, 0.8, 0.25, 1, 1), Lifetime = t.life, Rate = t.rate, Speed = t.speed, SpreadAngle = V2(180, 180), Acceleration = t.pull, Drag = 0.6, LockedToPart = t.still or false }) end
	if t.glint > 0 then make("ParticleEmitter", blade, "IdleGlint", { Texture = pic("glint"), Color = K(HOT), Size = N(0, 0, 0.35, 0.75, 1, 0), Transparency = N(0.1), Lifetime = R(0.3, 0.45), Rate = t.glint, Speed = R(0), LockedToPart = true, ZOffset = 0.4, LightEmission = 1, LightInfluence = 0 }) end
	-- 2. while slashing: trail on the blade, crescent in front of the body
	make("Trail", root, "SwingTrail", { Attachment0 = root.BladeBase, Attachment1 = root.BladeTip, Texture = pic("trail"), TextureMode = Enum.TextureMode.Stretch, Color = K(HOT, MAIN), Transparency = N(0, 0.15, 0.5, 0.5, 1, 1), Lifetime = 0.22, MinLength = 0.05, LightEmission = 0.7, LightInfluence = 0, FaceCamera = false }, "Swing")
	if w.theme ~= "steel" then
		local a = spot("Slash")
		-- Rotation 90 puts the belly of the crescent in front, 0 left, 180 right; it sweeps from right to left
		local function crescent(label, color, from, to, clear, emission, bright, z, delay)
			make("ParticleEmitter", a, label, { Texture = pic("slash"), Orientation = FLAT, EmissionDirection = UP, Speed = R(0.02), Lifetime = R(0.26), LockedToPart = true, Rotation = R(130), RotSpeed = R(-300), Color = K(color), Size = N(0, from * k, 1, to * k), Transparency = clear, LightEmission = emission, LightInfluence = 0, Brightness = bright, ZOffset = z }, "Swing", 1, delay)
		end
		crescent("ArcDeep", DEEP, 5.2, 6.6, N(0, 0.35, 0.5, 0.5, 1, 1), 0, 1, -0.1, 0.07)
		crescent("ArcMain", t.dark and DEEP or MAIN, 4.8, 6.2, N(0, 0, 0.55, 0.15, 1, 1), t.dark and 0 or 0.35, 1.5, 0, 0.07)
		crescent("ArcHot", t.dark and MAIN or HOT, 4.7, 5.9, N(0, 0.35, 0.4, 0.6, 0.75, 1, 1, 1), 0.6, 1, 0.1, 0.09)
		if not t.still then make("ParticleEmitter", a, "ArcBits", with { Size = N(0, s * 1.7, 0.7, s * 1.2, 1, 0), Lifetime = R(0.4, 0.9), Speed = R(6 * k, 13 * k), Drag = 4, SpreadAngle = V2(60, 12), EmissionDirection = Enum.NormalId.Front, Acceleration = V3(0, t.fall * 0.7, 0) }, "Swing", 10, 0.1) end
	end
	-- 3. on a hit: flash first, then sparks and ring, then something that lingers
	local h = spot("Impact")
	make("ParticleEmitter", h, "HitFlash", { Texture = pic("glint"), Color = K(HOT), Size = N(0, 4.5, 0.4, 3, 1, 0), Lifetime = R(0.16), Speed = R(0), Rotation = R(20, 70), LightEmission = 1, LightInfluence = 0, Brightness = 3, ZOffset = 1.5 }, "Hit", 1)
	make("ParticleEmitter", h, "HitGlow", { Texture = pic("glow"), Color = K(MAIN), Size = N(0, 2, 0.3, 4.5, 1, 5), Transparency = N(0, 0.2, 1, 1), Lifetime = R(0.24), Speed = R(0), LightEmission = t.dark and 0.2 or 1, LightInfluence = 0, ZOffset = 1 }, "Hit", 1)
	make("ParticleEmitter", h, "HitSparks", { Texture = pic("spark"), Color = K(HOT, MAIN), Size = N(0, 1.1, 1, 0), Lifetime = R(0.18, 0.38), Speed = R(14, 34), Drag = 6, SpreadAngle = V2(180, 180), Orientation = FAST, LightEmission = 1, LightInfluence = 0, Brightness = 2, ZOffset = 0.6 }, "Hit", 16)
	if t.ring then make("ParticleEmitter", h, "HitRing", { Texture = pic("ring"), Color = K(HOT, MAIN), Size = N(0, 0.5, 0.4, 4.2, 1, 5.2), Transparency = N(0, 0.1, 0.5, 0.5, 1, 1), Lifetime = R(0.28), Speed = R(0), LightEmission = 0.8, LightInfluence = 0, ZOffset = 0.8 }, "Hit", 1, 0.03) end
	if t.smoke then make("ParticleEmitter", h, "HitSmoke", { Texture = pic("smoke"), Color = K(MAIN, DEEP), Size = N(0, 0.8, 1, 3.2), Transparency = N(0, 0.55, 1, 1), Lifetime = R(0.5, 0.9), Speed = R(1, 4), Drag = 3, SpreadAngle = V2(180, 180), Rotation = R(0, 360), RotSpeed = R(-40, 40), LightEmission = 0.15, LightInfluence = 0.5 }, "Hit", 5, 0.04) end
	if t.burst > 0 then
		local big = t.still and s * 4 or s * 1.9
		make("ParticleEmitter", h, "HitBits", with { Size = N(0, big, 0.7, big * 0.75, 1, 0), Transparency = N(0, 0, 0.8, 0.2, 1, 1), Lifetime = t.still and R(0.09, 0.2) or R(0.6, 1.2), Speed = t.still and R(0) or R(5, 15), Drag = 4, SpreadAngle = V2(180, 180), Acceleration = V3(0, t.fall, 0), Rotation = R(0, 360), ZOffset = 0.5 }, "Hit", t.burst)
	end
	make("PointLight", h, "HitLight", { Color = MAIN, Brightness = 5, Range = 12 }, "Hit")
end
local out = {}
for name, w in WEAPONS do local ok, e = pcall(dress, name, w); table.insert(out, name .. ": " .. (ok and w.theme or "STOP " .. e)) end
return table.concat(out, "\n")
