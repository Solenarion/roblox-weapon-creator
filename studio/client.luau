-- Everything you see, on every player's own screen (RunContext Client). Effects are ordinary instances in the Tool: change them in Properties.
-- Attribute Play on an effect: "Swing" (while slashing) or "Hit" (at the impact); without it the effect simply always runs.
-- Count = particles per burst, Delay = seconds to wait.
local tool = script.Parent
local Players, Run, Debris = game:GetService("Players"), game:GetService("RunService"), game:GetService("Debris")
local handle = tool:WaitForChild("Handle")
local function holder() local c = tool.Parent; return c and c:IsDescendantOf(workspace) and c:FindFirstChildOfClass("Humanoid") and c or nil end
local function mine() return Players.LocalPlayer.Character == tool.Parent end

local function fire(d)
	local wait = d:GetAttribute("Delay") or 0
	task.delay(wait, function()
		if d:IsA("ParticleEmitter") then d:Emit(d:GetAttribute("Count") or 1)
		elseif d:IsA("Light") then
			local b = d:GetAttribute("Full") or d.Brightness; d:SetAttribute("Full", b); d.Enabled = true
			for i = 1, 0, -0.12 do d.Brightness = b * i; task.wait() end
			d.Enabled = false; d.Brightness = b
		else
			d.Enabled = true; task.wait(tool:GetAttribute("SwingTime")); d.Enabled = false
		end
	end)
end
local slash = handle:FindFirstChild("Slash") -- hangs in front of the body while slashing, not on the hand
local side = 1
local function swing()
	local c = holder(); local hrp = c and c:FindFirstChild("HumanoidRootPart"); if not hrp then return end
	for _, d in tool:GetDescendants() do if d:GetAttribute("Play") == "Swing" and not (slash and d:IsDescendantOf(slash)) then fire(d) end end
	if slash then
		side = -side
		local a = slash:Clone(); a.CFrame = CFrame.new(0, 0.1, -1.1) * CFrame.Angles(0, 0, math.rad(90 - side * (90 - tool:GetAttribute("Tilt")))) * slash.CFrame.Rotation; a.Parent = hrp
		for _, d in a:GetChildren() do fire(d) end
		Debris:AddItem(a, 1.5)
	end
end
local function hit()
	local at, set = tool:GetAttribute("HitAt"), tool:FindFirstChild("Impact", true); if not (at and set) then return end
	local a = set:Clone(); a.Parent = workspace.Terrain; a.WorldPosition = at
	for _, d in a:GetChildren() do fire(d) end
	Debris:AddItem(a, 2.5)
end
local last = 0
tool.Activated:Connect(function() -- your own swing shows at once, without waiting for the server
	if not mine() or os.clock() - last < tool:GetAttribute("Cooldown") then return end
	last = os.clock()
	local s = Instance.new("StringValue"); s.Name, s.Value, s.Parent = "toolanim", "Slash", tool -- Roblox's own slash animation; swap it for yours here
	swing()
end)
tool:GetAttributeChangedSignal("Swing"):Connect(function() if not mine() or os.clock() - last > 1 then swing() end end)
tool:GetAttributeChangedSignal("HitAt"):Connect(hit)

-- pieces with their own pivot (tassel, chain, ribbon) hang and swing
for _, p in tool:GetChildren() do
	if not (p:IsA("BasePart") and p:GetAttribute("Swings")) then continue end
	local w = p:WaitForChild("Joint"); local home = w.C0; local rest = w.C1:Inverse().Position; local len = math.max(rest.Magnitude, 0.2); rest = rest.Unit
	local pos, was
	Run.PreRender:Connect(function(dt)
		if not holder() or (workspace.CurrentCamera.CFrame.Position - handle.Position).Magnitude > 90 then pos = nil; return end
		dt = math.min(dt, 1 / 30)
		local from = handle.CFrame * home; local o = from.Position
		if not pos or (pos - o).Magnitude > len * 4 then pos = o - Vector3.yAxis * len; was = pos end
		local v = (pos - was) * math.exp(-3.2 * dt); was = pos
		pos += v - Vector3.yAxis * 55 * dt * dt; pos = o + (pos - o).Unit * len
		local d = from:VectorToObjectSpace(pos - o).Unit
		w.C0 = home * CFrame.fromRotationBetweenVectors(rest, d)
	end)
end
