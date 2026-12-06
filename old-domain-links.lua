-- Rewrite links that still point at the retired Quarto Pub copy of this blog
-- (https://uchidamizuki.quarto.pub/blog/...) to the canonical domain.
--
-- Post sources have been updated, but posts with executable code are rendered
-- from their frozen output (_freeze/), which keeps the old prose until the post
-- is re-executed. Applying the rewrite as a filter fixes the published HTML
-- without re-running any code. Once every post has been re-executed this filter
-- becomes a no-op and can be removed.

local OLD = "^https://uchidamizuki%.quarto%.pub/blog/"
local NEW = "https://uchidamizuki.com/blog/"

function Link(el)
  el.target = el.target:gsub(OLD, NEW)
  return el
end
