using System.Collections;
using System.Windows;
using System.Windows.Controls;
namespace ElbaWorld.ControlCenter.Controls;
public partial class LaneRibbon : UserControl
{
    public static readonly DependencyProperty ItemsSourceProperty = DependencyProperty.Register(nameof(ItemsSource), typeof(IEnumerable), typeof(LaneRibbon));
    public IEnumerable? ItemsSource { get => (IEnumerable?)GetValue(ItemsSourceProperty); set => SetValue(ItemsSourceProperty, value); }
    public LaneRibbon() => InitializeComponent();
}
