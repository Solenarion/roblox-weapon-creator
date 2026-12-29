-- Hits and the scabbard. Attributes on the Tool: Damage, Cooldown, Reach, Wear ("hip" or "back").
-- Own combat system? Delete the Activated part and set the attributes yourself: Swing (any new number) plays the slash, HitAt (a Vector3) the impact.
local tool = script.Parent
tool:WaitForChild("WeaponClient").Enabled = true -- off in StarterPack, or every player would run it there as well
local holster = tool:FindFirstChild("Holster")
if holster then holster.Parent = nil end -- the character wears it, the Tool must not carry it around

local function owner()
	local p = tool.Parent
	if p and p:IsA("Backpack") then return p.Parent.Character end
	return p and p:FindFirstChildOfClass("Humanoid") and p or nil
end
local function wear()
	if not holster then return end
	local c = owner(); local torso = c and (c:FindFirstChild(tool:GetAttribute("Wear") == "back" and "UpperTorso" or "LowerTorso") or c:FindFirstChild("Torso"))
	if not torso then holster.Parent = nil; return end
	if holster.Parent ~= c then
		local s, root = torso.Size, holster.Root; local old = root:FindFirstChild("Wear"); if old then old:Destroy() end
		local r6 = torso.Name == "Torso"; local at
		if tool:GetAttribute("Wear") == "back" then -- across the back, grip above the right shoulder
			local y = Vector3.new(-0.62, -0.78, 0).Unit; at = CFrame.fromMatrix(Vector3.new(s.X * 0.42, s.Y * 0.62, s.Z / 2 + 0.22), Vector3.zAxis:Cross(y) * -1, y)
		else -- left hip, grip in front, cutting edge up
			local y = Vector3.new(-0.14, -0.42, 0.9).Unit; local x = (Vector3.yAxis - y * y.Y).Unit; at = CFrame.fromMatrix(Vector3.new(-s.X / 2 - 0.16, r6 and -0.55 or s.Y * 0.35, -s.Z / 2 - 0.55), x, y)
		end
		local w = Instance.new("Weld"); w.Name, w.Part0, w.Part1, w.C0, w.Parent = "Wear", torso, root, at, root
		for _, p in holster:GetChildren() do -- a tassel on the sheathed weapon hangs down as well
			if p:GetAttribute("Swings") then p.Joint.C0 = CFrame.new(p.Joint.C0.Position) * CFrame.fromRotationBetweenVectors(p.Joint.C1:Inverse().Position.Unit, at:VectorToObjectSpace(-Vector3.yAxis)) end
		end
		holster.Parent = c
	end
	local out = tool.Parent == c
	for _, p in holster:GetChildren() do if p.Name:sub(1, 8) == "Sheathed" then p.Transparency = out and 1 or 0 end end
end
tool.AncestryChanged:Connect(function() task.defer(wear) end)
tool.Destroying:Connect(function() if holster then holster:Destroy() end end)
if tool.Parent:IsA("Backpack") then
	local plr = tool.Parent.Parent; if not plr.Character then plr.CharacterAdded:Wait() end
	plr.Character:WaitForChild("Humanoid", 10); plr.Character:WaitForChild("HumanoidRootPart", 10)
end
wear()

local last = 0
tool.Activated:Connect(function()
	local c = owner(); local hum = c and c:FindFirstChildOfClass("Humanoid"); local hrp = c and c:FindFirstChild("HumanoidRootPart")
	if not hrp or hum.Health <= 0 or os.clock() - last < tool:GetAttribute("Cooldown") then return end
	last = os.clock(); tool:SetAttribute("Swing", (tool:GetAttribute("Swing") or 0) + 1)
	task.wait(tool:GetAttribute("SwingTime") * 0.5)
	local reach = tool:GetAttribute("Reach"); local op = OverlapParams.new(); op.FilterDescendantsInstances = { c }
	local seen = {}
	for _, p in workspace:GetPartBoundsInBox(hrp.CFrame * CFrame.new(0, 0, -reach / 2), Vector3.new(reach, 5, reach), op) do
		local m = p:FindFirstAncestorOfClass("Model"); local h = m and m:FindFirstChildOfClass("Humanoid")
		if h and h.Health > 0 and not seen[h] then
			seen[h] = true; h:TakeDamage(tool:GetAttribute("Damage"))
			local to = m:GetPivot().Position; tool:SetAttribute("HitAt", to + (hrp.Position - to).Unit * 0.8 + Vector3.new(0, math.random() * 0.01, 0))
		end
	end
end)
