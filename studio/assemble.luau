--!nocheck
-- STEP A. Written by: forge.py tool FOLDER [FOLDER ...]. Run once with execute_luau in Edit, after every uploaded model was inserted in Workspace as "Import <weapon name>".
-- Makes one Tool a weapon that carries everything: meshes, grip, attachments, scabbard, scripts. Running it again replaces the old ones (effects included).
local WEAPONS = [==[@JSON@]==]
local WHERE = game.StarterPack
local STRENGTH = 1.5 -- of the glow
-- a weapon that glows: the asset ids of its uploaded pictures, for example ["Ember Fang"] = { weapon = 123, scabbard = 456 }
local GLOW = {}
-- a weapon that must sit differently in the hand: X tips the point forward or back, Z left or right, for example ["Ember Fang"] = CFrame.Angles(math.rad(-10), 0, 0)
local TWIST = {}

local SERVER, CLIENT = [==[
@SERVER@]==], [==[
@CLIENT@]==]
local TURN = CFrame.Angles(0, math.pi, 0) -- Roblox turns glTF half a turn: a model there faces +Z, here -Z
local function v(t) return Vector3.new(t[1], t[2], t[3]) end
local function part(name, parent)
	local h = Instance.new("Part"); h.Name, h.Size, h.Transparency = name, Vector3.new(0.3, 1, 0.3), 1; h.CFrame = CFrame.identity; h.Parent = parent
	return h
end
local function quiet(p) p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery, p.Massless = false, false, false, false, true end

local function build(W)
	local src = assert(workspace:FindFirstChild("Import " .. W.name), "nothing called 'Import " .. W.name .. "' in Workspace: insert the asset under that name first")
	local mesh, count = {}, 0
	for _, d in src:GetDescendants() do if d:IsA("MeshPart") then mesh[d.Name] = d end end
	local first = next(W.pieces)
	for name, p in W.pieces do -- proof that every piece came in as it was made; a scaled, mirrored or turned import stops here
		local m = assert(mesh[name], W.name .. ": piece missing after import: " .. name)
		assert((m.Size - v(p.size)).Magnitude < 0.02, name .. " came in at the wrong size: " .. tostring(m.Size))
		local want, got = v(p.center) - v(W.pieces[first].center), (TURN * mesh[first].CFrame:Inverse() * m.CFrame).Position
		assert((want - got).Magnitude < 0.02, ("%s is turned: expected %s, got %s"):format(name, tostring(want), tostring(got)))
	end
	local function put(name, root, as)
		local p = mesh[name]:Clone(); p.Name = as or name; local at = CFrame.new(v(W.pieces[name].center)) * TURN; p.CFrame = root.CFrame * at; quiet(p)
		p.RenderFidelity = Enum.RenderFidelity.Automatic; pcall(function() p.CollisionFidelity = Enum.CollisionFidelity.Box end)
		local id, look = (GLOW[W.name] or {})[W.pieces[name].atlas], p:FindFirstChildOfClass("SurfaceAppearance")
		if id and look then look.EmissiveMaskContent = Content.fromAssetId(id); look.EmissiveStrength = STRENGTH end
		local w = Instance.new("Weld"); w.Name, w.Part0, w.Part1 = "Joint", root, p
		local piv = W.points[name .. "Pivot"]; if piv then p:SetAttribute("Swings", true) end -- a piece with its own pivot can swing
		piv = piv and CFrame.new(v(piv)) or CFrame.identity
		w.C0, w.C1 = piv, at:Inverse() * piv; w.Parent = p; p.Parent = root.Parent; count += 1
	end
	local old = WHERE:FindFirstChild(W.name); if old then old:Destroy() end
	local tool = Instance.new("Tool"); tool.Name, tool.ToolTip, tool.CanBeDropped, tool.RequiresHandle = W.name, W.name, false, true
	local root = part("Handle", tool); quiet(root)
	local holster = Instance.new("Model"); holster.Name = "Holster"; local hroot = part("Root", holster); quiet(hroot); holster.PrimaryPart = hroot
	for name in W.pieces do
		if name ~= "Scabbard" then put(name, root, name == "Handle" and "Hilt" or name) end
		if W.wear ~= "none" then put(name, hroot, name ~= "Scabbard" and "Sheathed" .. name or nil) end
	end
	for name, at in W.points do local a = Instance.new("Attachment"); a.Name, a.Position, a.Parent = name, v(at), root end
	-- the blade points up when the arm is held forward, and the cutting edge (+X) looks away from the body
	tool.Grip = CFrame.fromMatrix(Vector3.zero, Vector3.zAxis, Vector3.yAxis, -Vector3.xAxis) * (TWIST[W.name] or CFrame.identity)
	local tip = W.points.BladeTip and W.points.BladeTip[2] or 4
	for k, x in { Damage = 10, Cooldown = 0.55, Reach = math.clamp(math.round(tip + 1.5), 4, 10), SwingTime = 0.34, Tilt = 50, Wear = W.wear } do tool:SetAttribute(k, x) end
	if W.wear ~= "none" then holster.Parent = tool else holster:Destroy() end
	for name, source in { WeaponServer = SERVER, WeaponClient = CLIENT } do
		local s = Instance.new("Script"); s.Name, s.Source, s.Parent = name, source, tool
		s.RunContext = name == "WeaponClient" and Enum.RunContext.Client or Enum.RunContext.Legacy
		s.Enabled = name ~= "WeaponClient" -- the server script turns it on
	end
	tool.Parent = WHERE; src:Destroy()
	return ("%s: %d meshes, worn: %s"):format(W.name, count, W.wear)
end
local out = {}
for _, W in game:GetService("HttpService"):JSONDecode(WEAPONS) do
	local ok, text = pcall(build, W); table.insert(out, ok and text or "STOP " .. W.name .. ": " .. text) -- one bad import doesn't hold up the others
end
return table.concat(out, "\n")
