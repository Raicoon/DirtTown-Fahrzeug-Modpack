--!strict
-- Keep the blade's pitch relative to the chassis while the push arms lift.
-- All driving, digging and hydraulics use the game's native systems.
local lift = machine.ram("lift_ram")
local level = machine.axis("blade_mount.level")
function step(dt: number)
    level:set(lift:command())
end
